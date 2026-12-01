
#!/usr/bin/env python3
"""
DEVASC v1.0 Skills Assessment
Python Webex ISS Tracking Bot

Features:
- Monitor a Cisco Webex room
- Accept commands such as /5
- Retrieve the current ISS position
- Reverse geocode coordinates using GraphHopper
- Send location reports to Webex

Install:
    python -m pip install requests
"""

import requests
import json
import urllib.parse
import time
from collections import deque

# ============================================================
# API CONFIGURATION
# ============================================================

WEBEX_API = "https://webexapis.com/v1"
ISS_API = "http://api.open-notify.org/iss-now.json"
GRAPHHOPPER_API = "https://graphhopper.com/api/1/geocode"

POLL_INTERVAL_SECONDS = 1
MAX_WAIT_SECONDS = 5
REQUEST_TIMEOUT = 20
MAX_MESSAGES = 50
MAX_PROCESSED_IDS = 1000


# ============================================================
# WEBEX AUTHENTICATION
# ============================================================

def get_access_token():

    choice = input(
        "Do you wish to use a hard-coded Webex token? (y/n) "
    ).strip().lower()

    if choice == "y":
        token = input("Paste your Webex access token: ").strip()
    else:
        token = input("What is your Webex access token? ").strip()

    if not token:
        raise ValueError("Webex access token cannot be empty.")

    if not token.lower().startswith("bearer "):
        token = "Bearer " + token

    return token


# ============================================================
# LIST WEBEX ROOMS
# ============================================================

def list_rooms(session):

    response = session.get(
        f"{WEBEX_API}/rooms",
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    rooms = response.json().get("items", [])

    print("\nList of available rooms:")

    for room in rooms:
        print(
            "Type: {}, Name: {}".format(
                room.get("type", ""),
                room.get("title", "")
            )
        )

    if not rooms:
        raise RuntimeError("No Webex rooms were returned.")

    return rooms


# ============================================================
# CHOOSE WEBEX ROOM
# ============================================================

def choose_room(rooms):

    while True:

        search_name = input(
            "\nWhich room should be monitored for /seconds messages? "
        ).strip()

        if not search_name:
            print("Please enter a room name.")
            continue

        matches = [
            room for room in rooms
            if search_name.casefold()
            in room.get("title", "").casefold()
        ]

        if matches:

            for room in matches:
                print("Found room: {}".format(room["title"]))

            return matches[0]["id"], matches[0]["title"]

        print(
            "Sorry, I didn't find any room with {!r} in it.".format(
                search_name
            )
        )


# ============================================================
# GET CURRENT ISS POSITION
# ============================================================

def get_iss_position():

    response = requests.get(
        ISS_API,
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    data = response.json()

    if data.get("message") != "success":
        raise RuntimeError(
            "ISS API did not return success: {}".format(data)
        )

    position = data["iss_position"]

    latitude = position["latitude"]
    longitude = position["longitude"]
    timestamp = data["timestamp"]

    time_string = time.ctime(timestamp)

    return latitude, longitude, timestamp, time_string


# ============================================================
# GRAPHHOPPER REVERSE GEOCODING
# ============================================================

def reverse_geocode(latitude, longitude, graphhopper_key):

    params = {
        "key": graphhopper_key,
        "reverse": "true",
        "point": "{},{}".format(latitude, longitude)
    }

    response = requests.get(
        GRAPHHOPPER_API,
        params=params,
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    data = response.json()

    hits = data.get("hits", [])

    if hits:
        return hits[0]

    return None


# ============================================================
# BUILD LOCATION REPORT
# ============================================================

def build_response(latitude, longitude, time_string, location):

    if not location:

        return (
            "ISS LOCATION REPORT\n\n"
            "Date/Time : {} GMT\n"
            "Latitude  : {}\n"
            "Longitude : {}\n\n"
            "Location  : No matching address found\n"
            "Status    : Over water or unpopulated area\n"
            "Source    : ISS Current Location API\n"
            "Geocoding : GraphHopper Reverse Geocoding"
        ).format(
            time_string,
            latitude,
            longitude
        )

    name = location.get("name", "")
    country = location.get("country", "")
    state = location.get("state", "")
    city = location.get("city", "")
    street = location.get("street", "")
    postcode = location.get("postcode", "")

    house_number = (
        location.get("housenumber")
        or location.get("house_number")
        or ""
    )

    # GraphHopper may return the street name in "name".
    if not street:
        street = name

    if house_number and street:
        address = "{} {}".format(house_number, street)
    elif street:
        address = street
    else:
        address = name

    report = [
        "ISS LOCATION REPORT",
        "",
        "Date/Time : {} GMT".format(time_string),
        "Latitude  : {}".format(latitude),
        "Longitude : {}".format(longitude),
        "",
        "Location  : {}".format(address or "Not available")
    ]

    if city:
        report.append("City      : {}".format(city))

    if state:
        report.append("State     : {}".format(state))

    if country:
        report.append("Country   : {}".format(country))

    if postcode:
        report.append("Postcode  : {}".format(postcode))

    report.extend([
        "",
        "Source    : ISS Current Location API",
        "Geocoding : GraphHopper Reverse Geocoding"
    ])

    return "\n".join(report)


# ============================================================
# SEND MESSAGE TO WEBEX
# ============================================================

def post_webex_message(session, room_id, message):

    response = session.post(
        f"{WEBEX_API}/messages",
        json={
            "roomId": room_id,
            "text": message
        },
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    return response.json().get("id")


# ============================================================
# GET EXISTING WEBEX MESSAGE IDS
# ============================================================

def get_existing_message_ids(session, room_id):

    response = session.get(
        f"{WEBEX_API}/messages",
        params={
            "roomId": room_id,
            "max": MAX_MESSAGES
        },
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    items = response.json().get("items", [])

    return {
        item.get("id")
        for item in items
        if item.get("id")
    }


# ============================================================
# PROCESS WEBEX COMMAND
# ============================================================

def process_command(session, room_id, message, graphhopper_key):

    seconds_text = message[1:].strip()

    if not seconds_text.isdigit():
        print("Ignoring invalid command: {}".format(message))
        return

    seconds = min(int(seconds_text), MAX_WAIT_SECONDS)

    print("Waiting {} seconds...".format(seconds))

    time.sleep(seconds)

    # Get ISS coordinates.
    latitude, longitude, timestamp, time_string = (
        get_iss_position()
    )

    print("\nISS coordinates: {}, {}".format(
        latitude,
        longitude
    ))

    # Reverse geocode with GraphHopper.
    print("Looking up location with GraphHopper...")

    location = reverse_geocode(
        latitude,
        longitude,
        graphhopper_key
    )

    if location:

        print("\nGraphHopper location found:")

        for field in [
            "name",
            "street",
            "city",
            "state",
            "country",
            "postcode"
        ]:
            value = location.get(field)

            if value:
                print("{}: {}".format(field, value))

    else:
        print("GraphHopper returned no matching address.")

    # Build report.
    response_message = build_response(
        latitude,
        longitude,
        time_string,
        location
    )

    print("\nSending to Webex:\n")
    print(response_message)

    # Send report.
    post_webex_message(
        session,
        room_id,
        response_message
    )

    print("\nMessage successfully sent to Webex.")


# ============================================================
# MAIN PROGRAM
# ============================================================

def main():

    print("=" * 55)
    print("DEVASC FINAL SKILLS ASSESSMENT")
    print("PYTHON WEBEX ISS TRACKING BOT")
    print("=" * 55)

    access_token = get_access_token()

    graphhopper_key = input(
        "Enter your GraphHopper API key: "
    ).strip()

    if not graphhopper_key:
        raise ValueError("GraphHopper API key cannot be empty.")

    # Create Webex session.
    session = requests.Session()

    session.headers.update({
        "Authorization": access_token
    })

    # List and choose room.
    rooms = list_rooms(session)

    room_id, room_title = choose_room(rooms)

    print("\nMonitoring Webex room: {}".format(room_title))
    print("Send a message such as /5. Press Ctrl+C to stop.")

    # Ignore messages that existed before startup.
    existing_ids = get_existing_message_ids(
        session,
        room_id
    )

    processed_ids = set(existing_ids)
    processed_order = deque(existing_ids)

    print(
        "Existing messages ignored: {}".format(
            len(processed_ids)
        )
    )

    try:

        while True:

            time.sleep(POLL_INTERVAL_SECONDS)

            response = session.get(
                f"{WEBEX_API}/messages",
                params={
                    "roomId": room_id,
                    "max": MAX_MESSAGES
                },
                timeout=REQUEST_TIMEOUT
            )

            response.raise_for_status()

            items = response.json().get("items", [])

            # Process oldest new message first.
            for item in reversed(items):

                message_id = item.get("id")

                message = (
                    item.get("text") or ""
                ).strip()

                if not message_id:
                    continue

                if message_id in processed_ids:
                    continue

                # Mark as processed before handling.
                processed_ids.add(message_id)
                processed_order.append(message_id)

                # Keep memory limited.
                while len(processed_order) > MAX_PROCESSED_IDS:

                    old_id = processed_order.popleft()
                    processed_ids.discard(old_id)

                # Only process slash commands.
                if not message.startswith("/"):
                    continue

                print(
                    "\nReceived command: {}".format(message)
                )

                process_command(
                    session,
                    room_id,
                    message,
                    graphhopper_key
                )

    except KeyboardInterrupt:

        print("\nBot stopped by user (Ctrl+C).")


# ============================================================
# PROGRAM ENTRY POINT
# ============================================================

if __name__ == "__main__":

    try:
        main()

    except requests.RequestException as exc:

        print("\nNetwork/API request error: {}".format(exc))

    except (KeyError, ValueError, RuntimeError) as exc:

        print("\nError: {}".format(exc))
