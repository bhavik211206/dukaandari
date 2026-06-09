# Setup Instructions - Dukandari

Follow these steps to set up and run the Dukandari Smart Retail Management System locally.

## Prerequisites
- Python 3.8+
- MySQL Server installed and running
- `pip` (Python package manager)

## Step 1: Install Dependencies
Install the required Python packages:
```bash
pip install -r requirements.txt
```

## Step 2: Database Configuration
1. Open MySQL and create a database:
   ```sql
   CREATE DATABASE dukandari_db;
   ```
2. Open the `.env` file and update your MySQL credentials:
   ```env
   DATABASE_URL=mysql+mysqlconnector://root:<password>@localhost/dukandari_db
   ```

## Step 3: Initialize Database
Run the initialization script to create tables and a default admin user:
```bash
python init_db.py
```
**Default Credentials:**
- **Username**: `admin`
- **Password**: `admin123`

## Step 4: Run the Application
Start the Flask development server:
```bash
python app.py
```
Open your browser and navigate to `http://127.0.0.1:5000`.
