# README for System Information Collector

## Project Overview
This project is a back-end application that collects system information using the `psutil` library. It is built with FastAPI and provides API endpoints to retrieve CPU, memory, disk, and network statistics. The collected data can be utilized by a front-end application for monitoring system performance.

## Project Structure
```
Backend
├── app
│   ├── __init__.py
│   ├── main.py
│   ├── routers
│   │   ├── __init__.py
│   │   └── system.py
│   └── services
│       ├── __init__.py
│       └── monitor.py
├── requirements.txt
└── README.md
```

## Setup Instructions

1. **Clone the Repository**
   ```bash
   git clone <repository-url>
   cd Backend
   ```

2. **Create a Virtual Environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. **Run the Application**
   ```bash
   uvicorn app.main:app --reload
   ```

2. **Access the API**
   The API will be available at `http://127.0.0.1:8000`. You can access the following endpoints:
   - `/api/cpu`: Get CPU usage information.
   - `/api/memory`: Get memory usage information.
   - `/api/disk`: Get disk usage information.
   - `/api/network`: Get network statistics.

## Example
To get CPU information, you can use a tool like `curl` or Postman:
```bash
curl http://127.0.0.1:8000/api/cpu
```

## License
This project is licensed under the MIT License. See the LICENSE file for more details.