# NSE Report Downloader

An automated web scraping application for downloading National Stock Exchange (NSE) reports with a user-friendly Streamlit dashboard.

## Features

- **Automated Report Downloads**: Download NSE reports automatically using Selenium WebDriver
- **User Authentication**: Secure login/signup system with password hashing
- **Scheduled Downloads**: Schedule report downloads at specific times with email notifications
- **File Organization**: Automatically organizes downloaded files by type (CSV, PDF, DAT, etc.)
- **Dashboard Analytics**: View download statistics and file distribution charts
- **Activity Logging**: Track all download activities with detailed logs
- **Stock Analysis**: Analyze short selling data with highest/lowest quantity insights
- **Email Notifications**: Gmail integration for download confirmations

## Project Structure

```
nse/
├── app.py                 # Main Streamlit application with authentication
├── pages/
│   └── dashboard.py       # Dashboard with download controls and analytics
├── final.py              # Standalone NSE report downloader
├── nsebot.py             # Core NSE bot with advanced features
├── google_apis.py        # Gmail API integration
├── send_email.py         # Email notification utilities
├── reports/              # Downloaded reports organized by file type
│   ├── csv/
│   ├── pdf/
│   ├── dat/
│   └── ...
├── driver/               # Chrome WebDriver
└── ouput images/         # Application screenshots
```

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd nse
   ```

2. **Install dependencies**
   ```bash
   pip install streamlit selenium pandas matplotlib bcrypt requests fake-useragent PyPDF2 dbfread google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client schedule
   ```

3. **Download Chrome WebDriver**
   - Download ChromeDriver from [here](https://chromedriver.chromium.org/)
   - Place `chromedriver.exe` in the `driver/` folder

4. **Setup Gmail API (Optional)**
   - Create a Google Cloud project
   - Enable Gmail API
   - Download `credentials.json` and place in project root
   - Required for email notifications

## Usage

### Web Application
```bash
streamlit run app.py
```

### Standalone Script
```bash
python final.py
```

### Advanced Bot Features
```bash
python nsebot.py
```

## Configuration

Update file paths in the scripts:
- `download_folder`: Directory for downloaded reports
- `chrome_driver_folder`: Path to ChromeDriver executable
- Image paths for dashboard backgrounds

## Features Overview

### Authentication System
- Secure user registration and login
- Password hashing with bcrypt
- Session management

### Download Capabilities
- Manual download with one-click
- Scheduled downloads with date/time selection
- Automatic file validation and organization
- Support for multiple file formats (CSV, PDF, DAT, DBF, etc.)

### Dashboard Analytics
- File distribution charts
- Download activity logs
- Stock analysis with short selling data
- Real-time download status

### Email Integration
- Gmail API for notifications
- Download confirmation emails
- Scheduled download alerts

## File Types Supported

- **CSV**: Market data, trading statistics
- **DAT**: Binary market data files
- **PDF**: Reports and documentation
- **DBF**: Database files
- **XLS/XLSX**: Excel reports
- **ZIP**: Compressed archives
- **DOC**: Word documents
- **TXT**: Text files

## Security Features

- Password hashing and secure authentication
- Session management
- Credential file exclusion from version control
- Input validation and error handling

## Logging

All activities are logged with timestamps:
- Download attempts and results
- File validation status
- Error tracking and debugging
- User authentication events

## Requirements

- Python 3.7+
- Chrome browser
- ChromeDriver
- Internet connection
- Gmail account (for notifications)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is for educational purposes. Please ensure compliance with NSE's terms of service when using this tool.

## Disclaimer

This tool is designed for legitimate research and analysis purposes. Users are responsible for complying with NSE's terms of service and applicable regulations.

## Support

For issues or questions, please check the activity logs in the dashboard or review the console output for debugging information.