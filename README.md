# 🚗 Used Car Model Encyclopedia and FAQ Inquiry System

This is a digital car encyclopedia where you can look up all the key information about a specific car model, such as **market price, recall history, and FAQs**, based on actual data from major domestic used car sites.

## ✨ Key Features

- **Integrated Data Collection**: Periodically and automatically collects data from various used car sites such as KCar, Encar, and KB Chachacha.
- **Comprehensive Information by Model**: Search for a desired car model to check all of the following information on one page:
  - **Real-time Market Price Information**: Provides the average, lowest, and highest prices by year, compiled from data from various sites.
  - **Full Recall History**: You can identify potential defects by inquiring about all official recall information provided by the government (car.go.kr).
  - **Expert FAQ**: Provides answers to questions that users are curious about, such as model-specific chronic issues and maintenance tips.
- **Interactive Dashboard**: Anyone can easily search and check information through an intuitive UI based on Streamlit.

## 📊 Data Sources

- **Used Car Market Price Information**:
  - **KCar (kcar.com)**
  - **Encar (encar.com)**
  - **KB Chachacha (kbachachacha.com)**
- **Recall Information**:
  - **Automobile Recall Center (car.go.kr)**

## 🛠️ Tech Stack

- **Framework**: Streamlit
- **Data Crawling**: Requests, BeautifulSoup4
- **Data Handling**: Pandas
- **Database**: MySQL
- **Scheduling**: Schedule
- **Visualization**: Plotly Express

## 🚀 Quick Start

### 1. Automatic Installation (Recommended)

This project provides an interactive installation script (`setup.py`) for user convenience.

```bash
# 1. Clone the repository
git clone [repository-url]
cd pj1-main

# 2. Run the automatic installation script
python setup.py
```

> When you run `setup.py`, all processes such as Python version check, installation of required packages, directory creation, DB information input and setup, schema creation, and sample data creation confirmation are automatically performed.

### 2. Execution

**For Windows Users**

You can run it conveniently by double-clicking the `start.bat` file in the project root to open a menu.

**Direct Execution**

```bash
# 1. Run the web application
streamlit run ui/streamlit_app.py

# 2. Run data collection (recommended for the first run)
python run.py crawl

# 3. Run the automation scheduler (background)
python scheduler_enhanced.py
```

## 📁 Project Structure

```
pj1-main/
├── crawlers/              # Data collection module
│   ├── integrated_crawler_system.py # Integrated crawler
│   ├── kcar_crawler.py        # KCar crawler
│   ├── encar_crawler.py       # Encar crawler
│   ├── kbchachacha_crawler.py # KB Chachacha crawler
│   └── recall_crawler.py      # Recall information crawler
├── database/              # Database related
│   ├── db_helper.py           # DB helper functions
│   └── database_schema.py     # DB schema management
├── ui/                    # User interface
│   └── streamlit_app.py       # Streamlit web app
├── config/                # Configuration files
├── logs/                  # Log files
├── data/                  # Data files (backups, etc.)
├── scheduler_enhanced.py    # Automation scheduler
├── init_data.py             # Sample data generator
├── run.py                   # Main execution script
├── setup.py                 # Automatic installation script
├── start.bat                # Windows execution batch file
├── .env.example             # Environment variable template
└── README.md                # Project guide
```

## ⚙️ Environment Variable Settings

Copy the `.env.example` file to `.env` and set the database connection information by running `setup.py` or by directly modifying the contents of the file.

```env
# === Database Settings (Required) ===
DB_HOST=localhost
DB_PORT=3306
DB_USER=your_user
DB_PASSWORD=your_password
DB_NAME=car_analysis_db
```

## 📞 Contact

- **Email**: jihanki3@naver.com
- **GitHub Issues**: Please report bugs or request features on the project's issue page.
