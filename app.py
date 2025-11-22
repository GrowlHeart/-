from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
import bcrypt

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///automarket.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'secret-key-123'
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    surname = db.Column(db.String(50), nullable=False)
    login = db.Column(db.String(50), nullable=False, unique=True)
    password_hash = db.Column(db.String(60), nullable=False)
    telephone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100))
    address = db.Column(db.Text)

    def set_password(self, password):
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
    def check_password(self, password):
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Integer, nullable=False)
    old_price = db.Column(db.Integer)
    image = db.Column(db.String(500))
    stock = db.Column(db.Boolean, default=True)
    category = db.Column(db.String(50))

def init_products():
    """Добавить тестовые товары в базу"""
    products_data = [
        {"name": "Воздушный фильтр двигателя", "price": 1346, "old_price": 2346, "image": "https://avatars.mds.yandex.net/get-mpic/5234464/2a0000019278992363d01a948c4492e9a08c/orig", "stock": True, "category": "Фильтры"},
        {"name": "Масляный фильтр", "price": 856, "old_price": 1200, "image": "https://maks-plus.ru/uploads/spareparts/2/24981/thumb_300_300.jpg", "stock": True, "category": "Фильтры"},
        {"name": "Тормозные колодки", "price": 2890, "old_price": 3500, "image": "https://avatars.mds.yandex.net/get-mpic/12636049/2a0000018d8fd2a907d390fe2c7f157fecb2/orig", "stock": False, "category": "Тормозная система"},
        {"name": "Амортизатор передний", "price": 4230, "old_price": 5200, "image": "https://avatars.mds.yandex.net/get-mpic/16477657/2a000001988919a9b4a94bd3a7c22f1f14f3/orig", "stock": True, "category": "Подвеска"},
        {"name": "Шины летние", "price": 3740, "old_price": 5500, "image": "https://xn--161-5cdzszlzil8e.xn--p1ai/files/tyres/images/1704463239.jpg", "stock": False, "category": "Шины"},
        {"name": "Моторное масло 5W-30", "price": 1890, "old_price": 2200, "image": "https://cdn1.ozone.ru/s3/multimedia-b/6674786831.jpg", "stock": True, "category": "Моторные масла"},
        {"name": "Тормозной диск", "price": 3450, "old_price": 4100, "image": "https://avatars.mds.yandex.net/get-mpic/11385384/2a0000018c3969f4f88fdced241df29a8bb6/9hq", "stock": True, "category": "Тормозная система"},
        {"name": "Ремень ГРМ", "price": 2150, "old_price": 2800, "image": "https://img.joomcdn.net/76ef865f3bab19d17beecb16fa43232650ea9394_original.jpeg", "stock": False, "category": "Двигатель"}
    ]
    
    for product_data in products_data:
        existing_product = Product.query.filter_by(name=product_data["name"]).first()
        if not existing_product:
            product = Product(**product_data)
            db.session.add(product)
    
    db.session.commit()

with app.app_context():
    db.create_all()
    init_products()

def get_cart():
    """Получить корзину из сессии"""
    if 'cart' not in session:
        session['cart'] = {}
    return session['cart']

def save_cart(cart):
    """Сохранить корзину в сессию"""
    session['cart'] = cart
    session.modified = True

def calculate_cart_total(cart):
    """Рассчитать общую сумму корзины"""
    total = 0
    for product_id, item in cart.items():
        product = Product.query.get(int(product_id))
        if product:
            total += product.price * item['quantity']
    return total

@app.route('/')
def index():
    user_logged_in = 'user_id' in session
    user_name = session.get('user_name', '')
    cart = get_cart()
    cart_count = sum(item['quantity'] for item in cart.values())
    return render_template('index.html', user_logged_in=user_logged_in, user_name=user_name, cart_count=cart_count)

@app.route('/index')
def index_redirect():
    return redirect(url_for('index'))

@app.route('/catalog')
def catalog():
    user_logged_in = 'user_id' in session
    user_name = session.get('user_name', '')
    products = Product.query.all()
    cart = get_cart()
    cart_count = sum(item['quantity'] for item in cart.values())
    return render_template('catalog.html', user_logged_in=user_logged_in, user_name=user_name, products=products, cart_count=cart_count)

@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему', 'error')
        return redirect(url_for('login'))
    
    product = Product.query.get(product_id)
    if not product:
        flash('Товар не найден', 'error')
        return redirect(url_for('catalog'))
    
    if not product.stock:
        flash('Товара нет в наличии', 'error')
        return redirect(url_for('catalog'))
    
    cart = get_cart()
    
    if str(product_id) in cart:
        cart[str(product_id)]['quantity'] += 1
    else:
        cart[str(product_id)] = {
            'quantity': 1,
            'name': product.name,
            'price': product.price,
            'image': product.image
        }
    
    save_cart(cart)
    flash('Товар добавлен в корзину', 'success')
    return redirect(url_for('catalog'))

@app.route('/update_cart', methods=['POST'])
def update_cart():
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему', 'error')
        return redirect(url_for('login'))
    
    product_id = request.form.get('product_id')
    action = request.form.get('action')
    
    if not product_id:
        flash('Ошибка: товар не указан', 'error')
        return redirect(url_for('cart'))
    
    cart = get_cart()
    
    if action == 'remove':
        if str(product_id) in cart:
            del cart[str(product_id)]
            flash('Товар удален из корзины', 'success')
    elif action == 'increase':
        if str(product_id) in cart:
            cart[str(product_id)]['quantity'] += 1
            flash('Количество увеличено', 'success')
    elif action == 'decrease':
        if str(product_id) in cart:
            if cart[str(product_id)]['quantity'] > 1:
                cart[str(product_id)]['quantity'] -= 1
                flash('Количество уменьшено', 'success')
            else:
                del cart[str(product_id)]
                flash('Товар удален из корзины', 'success')
    
    save_cart(cart)
    return redirect(url_for('cart'))

@app.route('/cart')
def cart():
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему', 'error')
        return redirect(url_for('login'))
    
    cart = get_cart()
    cart_items = []
    total = 0
    
    for product_id, item in cart.items():
        product = Product.query.get(int(product_id))
        if product:
            item_total = product.price * item['quantity']
            total += item_total
            cart_items.append({
                'id': product_id,
                'name': item['name'],
                'price': product.price,
                'old_price': product.old_price,
                'image': item['image'],
                'quantity': item['quantity'],
                'item_total': item_total
            })
    
    # Доставка и скидка (фиксированные значения как в примере)
    delivery = 500
    discount = 797
    final_total = total + delivery - discount
    
    cart_count = sum(item['quantity'] for item in cart.values())
    
    return render_template('shopping_cart.html', 
                         user_logged_in=True, 
                         user_name=session['user_name'],
                         cart_items=cart_items,
                         total=total,
                         delivery=delivery,
                         discount=discount,
                         final_total=final_total,
                         cart_count=cart_count)

@app.route('/empty_cart')
def empty_cart():
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему', 'error')
        return redirect(url_for('login'))
    
    cart = get_cart()
    cart_count = sum(item['quantity'] for item in cart.values())
    return render_template('empty_shopping_cart.html', 
                         user_logged_in=True, 
                         user_name=session['user_name'],
                         cart_count=cart_count)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        surname = request.form['surname']
        login = request.form['login']
        password = request.form['password']
        telephone = request.form['telephone']
        email = request.form.get('email', '')
        
        existing_user = User.query.filter_by(login=login).first()
        if existing_user:
            flash('Пользователь с таким логином уже существует', 'error')
            return render_template('register.html')
        
        new_user = User(
            name=name,
            surname=surname,
            login=login,
            telephone=telephone,
            email=email
        )
        new_user.set_password(password)
        
        try:
            db.session.add(new_user)
            db.session.commit()
            flash('Регистрация успешна! Теперь вы можете войти.', 'success')
            return redirect(url_for('login'))
        except:
            db.session.rollback()
            flash('Ошибка при регистрации', 'error')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login = request.form['login']
        password = request.form['password']
        
        user = User.query.filter_by(login=login).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['user_login'] = user.login
            session['user_name'] = user.name
            flash(f'Добро пожаловать, {user.name}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Неверный логин или пароль', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему', 'error')
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        user.name = request.form.get('firstName', user.name)
        user.surname = request.form.get('lastName', user.surname)
        user.telephone = request.form.get('phone', user.telephone)
        user.email = request.form.get('email', user.email)
        user.address = request.form.get('address', user.address)
        
        try:
            db.session.commit()
            session['user_name'] = user.name
            flash('Данные успешно обновлены!', 'success')
            return redirect(url_for('profile'))
        except:
            db.session.rollback()
            flash('Ошибка при обновлении данных', 'error')
    
    cart = get_cart()
    cart_count = sum(item['quantity'] for item in cart.values())
    
    return render_template('profile.html', 
                         user_logged_in=True, 
                         user_name=session['user_name'],
                         user_data=user,
                         cart_count=cart_count)

@app.route('/order')
def order():
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему', 'error')
        return redirect(url_for('login'))
    
    cart = get_cart()
    cart_count = sum(item['quantity'] for item in cart.values())
    
    return render_template('order.html', user_logged_in=True, user_name=session['user_name'], cart_count=cart_count)

@app.route('/making_purchase')
def making_purchase():
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему', 'error')
        return redirect(url_for('login'))
    
    cart = get_cart()
    if not cart:
        flash('Корзина пуста', 'error')
        return redirect(url_for('cart'))
    
    cart_count = sum(item['quantity'] for item in cart.values())
    return render_template('making_a_purchase.html', user_logged_in=True, user_name=session['user_name'], cart_count=cart_count)

@app.route('/successful_purchase')
def successful_purchase():
    if 'user_id' not in session:
        flash('Пожалуйста, войдите в систему', 'error')
        return redirect(url_for('login'))
    
    # Очищаем корзину после успешного заказа
    session['cart'] = {}
    session.modified = True
    flash('Заказ успешно оформлен!', 'success')
    
    return render_template('successful_purchase.html', user_logged_in=True, user_name=session['user_name'])

@app.route('/partners')
def partners():
    user_logged_in = 'user_id' in session
    user_name = session.get('user_name', '')
    cart = get_cart()
    cart_count = sum(item['quantity'] for item in cart.values())
    return render_template('partners.html', user_logged_in=user_logged_in, user_name=user_name, cart_count=cart_count)

@app.route('/suppliers')
def suppliers():
    user_logged_in = 'user_id' in session
    user_name = session.get('user_name', '')
    cart = get_cart()
    cart_count = sum(item['quantity'] for item in cart.values())
    return render_template('suppliers.html', user_logged_in=user_logged_in, user_name=user_name, cart_count=cart_count)

if __name__ == '__main__':
    app.run(debug=True)