import os
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from models import db, User, Product, Inventory, Bill, BillItem

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev_key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize DB
db.init_app(app)

# Login Manager
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Routes ---

@app.route('/')
def index():
    return render_template('home.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Invalid username or password', 'danger')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'warning')
        else:
            hashed_pw = generate_password_hash(password)
            new_user = User(username=username, email=email, password_hash=hashed_pw)
            db.session.add(new_user)
            db.session.commit()
            flash('Registration successful!', 'success')
            return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

@app.route('/products')
@login_required
def products():
    return render_template('products.html')

@app.route('/inventory')
@login_required
def inventory():
    return render_template('inventory.html')

@app.route('/billing')
@login_required
def billing():
    return render_template('billing.html')

@app.route('/reports')
@login_required
def reports():
    return render_template('reports.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

# --- API Endpoints ---

@app.route('/api/products', methods=['GET'])
@login_required
def get_products():
    query = request.args.get('query', '')
    if query:
        products = Product.query.filter((Product.name.like(f'%{query}%')) | (Product.sku.like(f'%{query}%'))).all()
    else:
        products = Product.query.all()
    
    return jsonify([{
        'id': p.id,
        'name': p.name,
        'category': p.category,
        'sku': p.sku,
        'price': p.price,
        'stock': p.inventory.stock_quantity if p.inventory else 0
    } for p in products])

@app.route('/api/products', methods=['POST'])
@login_required
def add_product():
    data = request.json
    new_product = Product(
        name=data['name'],
        category=data['category'],
        sku=data['sku'],
        price=float(data['price']),
        description=data.get('description', '')
    )
    db.session.add(new_product)
    db.session.flush() # To get ID before commit
    
    # Create inventory record
    new_inventory = Inventory(
        product_id=new_product.id,
        stock_quantity=int(data.get('stock', 0)),
        low_stock_threshold=int(data.get('low_stock', 10))
    )
    db.session.add(new_inventory)
    db.session.commit()
    return jsonify({'message': 'Product added successfully', 'id': new_product.id})

@app.route('/api/products/<int:id>', methods=['DELETE'])
@login_required
def delete_product(id):
    product = Product.query.get_or_404(id)
    db.session.delete(product)
    db.session.commit()
    return jsonify({'message': 'Product deleted'})

@app.route('/api/billing/generate', methods=['POST'])
@login_required
def generate_bill():
    data = request.json
    items = data['items']
    
    bill = Bill(
        customer_name=data.get('customerName', 'Cash'),
        customer_phone=data.get('customerPhone', ''),
        total_amount=float(data['subtotal']),
        discount=float(data['discount']),
        final_amount=float(data['total']),
        user_id=current_user.id
    )
    db.session.add(bill)
    db.session.flush()
    
    for item in items:
        # Check stock
        inv = Inventory.query.filter_by(product_id=item['id']).first()
        if inv:
            if inv.stock_quantity < item['qty']:
                return jsonify({'error': f"Insufficient stock for {item['name']}"}), 400
            inv.stock_quantity -= item['qty']
        
        bill_item = BillItem(
            bill_id=bill.id,
            product_id=item['id'],
            quantity=item['qty'],
            unit_price=item['price'],
            subtotal=item['price'] * item['qty']
        )
        db.session.add(bill_item)
    
    db.session.commit()
    return jsonify({'message': 'Bill generated successfully', 'bill_id': bill.id})

@app.route('/api/stats', methods=['GET'])
@login_required
def get_stats():
    # Basic aggregation for dashboard
    from sqlalchemy import func
    today = datetime.now().date()
    
    daily_revenue = db.session.query(func.sum(Bill.final_amount)).filter(func.date(Bill.created_at) == today).scalar() or 0
    daily_bills = Bill.query.filter(func.date(Bill.created_at) == today).count()
    low_stock_items = Inventory.query.filter(Inventory.stock_quantity <= Inventory.low_stock_threshold).count()
    
    return jsonify({
        'revenue': daily_revenue,
        'bills': daily_bills,
        'lowStock': low_stock_items
    })

if __name__ == '__main__':
    with app.app_context():
        # This will create tables if they don't exist
        # Note: In production, use migrations
        # db.create_all() 
        pass
    app.run(debug=True)
