from app import app
from models import db, User
from werkzeug.security import generate_password_hash

def init_db():
    with app.app_context():
        print("Creating database tables...")
        db.create_all()
        
        # Create default admin if it doesn't exist
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            print("Creating default admin user...")
            hashed_pw = generate_password_hash('admin123')
            admin = User(username='admin', email='admin@dukandari.com', password_hash=hashed_pw, role='admin')
            db.session.add(admin)
            db.session.commit()
            print("Admin user created (admin / admin123)")
        else:
            print("Admin user already exists.")
        
        print("Database initialization complete.")

if __name__ == '__main__':
    init_db()
