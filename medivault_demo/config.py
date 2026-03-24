import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ✅ MySQL connection (password 'localhost@123' encoded with %40)
DATABASE_NAME = "medivault"
DATABASE_URI = f"mysql+pymysql://root:localhost%40123@localhost/{DATABASE_NAME}"

# Flask secret key
SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key'
