# Python Webex ISS Tracking Bot

A Python-based automation project that integrates Cisco Webex, the International Space Station (ISS) Current Location API, and GraphHopper Reverse Geocoding API.

The bot monitors a selected Webex room for user commands, retrieves the current ISS coordinates, converts geographic coordinates into a readable location when available, and sends an automated report back to Webex.

## Features

- Cisco Webex REST API integration
- Webex room selection and message monitoring
- Command-based execution using `/seconds`
- Real-time ISS latitude and longitude retrieval
- GraphHopper reverse geocoding
- Automated location report delivery to Webex
- JSON response processing and API error handling

## Technology Stack

- Python
- Cisco Webex REST API
- ISS Current Location API
- GraphHopper Geocoding API
- Requests
- JSON

## How It Works

1. Authenticate using a Cisco Webex access token.
2. Select a Webex room to monitor.
3. Send a command such as `/5` in the selected room.
4. The bot waits for the requested number of seconds (up to 5 seconds for testing).
5. The bot retrieves the ISS coordinates.
6. GraphHopper attempts to identify the corresponding location.
7. The bot sends an ISS location report to the Webex room.

## Installation

Install the required Python dependency:

```bash
pip install requests
```

## Configuration

The application requests the following credentials at runtime:

- Cisco Webex access token
- GraphHopper API key

Do not publish access tokens, API keys, or other credentials.

## Run the Application

```bash
python devas c_sa_completed.py
```

Use the actual filename `devasc_sa_completed.py` when running the command:

```bash
python devasc_sa_completed.py
```

## Testing
### Successful Webex Bot Execution

The following screenshot shows the bot successfully receiving a `/5` command, retrieving the ISS coordinates, and sending the location report to a Webex room.

![Webex ISS Bot Successful Report](webex-iss-report.PNG)
The application was tested with live API integration. A Webex command was successfully received, ISS coordinates were retrieved, reverse geocoding was attempted, and the resulting report was successfully sent to the selected Webex room.

A location may display "No matching address found" when the ISS is above an ocean or an unpopulated area.

## Project Status

Functional prototype — successfully tested.

## Author

Setyadi Wibisono
