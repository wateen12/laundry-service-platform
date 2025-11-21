from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    """نموذج المستخدم - للعملاء وأصحاب المغاسل"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(20))
    user_type = db.Column(db.String(20), nullable=False)  # 'customer' أو 'laundry_owner'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # العلاقات
    orders = db.relationship('Order', backref='customer', lazy=True, foreign_keys='Order.customer_id')
    laundries = db.relationship('Laundry', backref='owner', lazy=True)
    reviews = db.relationship('Review', backref='author', lazy=True)
    
    def set_password(self, password):
        """تشفير كلمة المرور"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """التحقق من كلمة المرور"""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'


class Laundry(db.Model):
    """نموذج المغسلة"""
    __tablename__ = 'laundries'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    address = db.Column(db.String(200), nullable=False)
    neighborhood = db.Column(db.String(100))  # الحي
    city = db.Column(db.String(50), default='سكاكا')
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    working_hours = db.Column(db.String(100), default='24 ساعة')
    is_active = db.Column(db.Boolean, default=True)
    image_url = db.Column(db.String(255))
    owner_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # العلاقات
    services = db.relationship('Service', backref='laundry', lazy=True, cascade='all, delete-orphan')
    orders = db.relationship('Order', backref='laundry', lazy=True)
    reviews = db.relationship('Review', backref='laundry', lazy=True, cascade='all, delete-orphan')
    
    @property
    def average_rating(self):
        """حساب متوسط التقييم"""
        if not self.reviews:
            return 0
        return sum(review.rating for review in self.reviews) / len(self.reviews)
    
    @property
    def total_reviews(self):
        """عدد التقييمات"""
        return len(self.reviews)
    
    def __repr__(self):
        return f'<Laundry {self.name}>'


class Service(db.Model):
    """نموذج الخدمة - أنواع الخدمات التي تقدمها المغسلة"""
    __tablename__ = 'services'
    
    id = db.Column(db.Integer, primary_key=True)
    laundry_id = db.Column(db.Integer, db.ForeignKey('laundries.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)  # مثل: غسيل + كي، غسيل فقط، كي فقط
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(20), default='قطعة')  # قطعة، كيلو، إلخ
    is_available = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Service {self.name} - {self.price} ريال>'


class Order(db.Model):
    """نموذج الطلب"""
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(20), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    laundry_id = db.Column(db.Integer, db.ForeignKey('laundries.id'), nullable=False)
    
    # تفاصيل الطلب
    status = db.Column(db.String(20), default='pending')  # pending, confirmed, in_progress, ready, delivered, cancelled
    total_price = db.Column(db.Float, nullable=False)
    notes = db.Column(db.Text)
    
    # معلومات التوصيل
    delivery_address = db.Column(db.String(200))
    delivery_phone = db.Column(db.String(20))
    
    # التواريخ
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    confirmed_at = db.Column(db.DateTime)
    ready_at = db.Column(db.DateTime)
    delivered_at = db.Column(db.DateTime)
    
    # العلاقات
    items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')
    
    @property
    def status_ar(self):
        """ترجمة حالة الطلب للعربية"""
        status_map = {
            'pending': 'قيد الانتظار',
            'confirmed': 'تم التأكيد',
            'in_progress': 'قيد التنفيذ',
            'ready': 'جاهز للاستلام',
            'delivered': 'تم التسليم',
            'cancelled': 'ملغي'
        }
        return status_map.get(self.status, self.status)
    
    def __repr__(self):
        return f'<Order {self.order_number}>'


class OrderItem(db.Model):
    """نموذج عنصر الطلب - تفاصيل الخدمات في الطلب"""
    __tablename__ = 'order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    service_id = db.Column(db.Integer, db.ForeignKey('services.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    price = db.Column(db.Float, nullable=False)  # السعر وقت الطلب
    
    # العلاقات
    service = db.relationship('Service')
    
    @property
    def subtotal(self):
        """حساب المجموع الفرعي"""
        return self.quantity * self.price
    
    def __repr__(self):
        return f'<OrderItem {self.service.name} x{self.quantity}>'


class Review(db.Model):
    """نموذج التقييم والمراجعة"""
    __tablename__ = 'reviews'
    
    id = db.Column(db.Integer, primary_key=True)
    laundry_id = db.Column(db.Integer, db.ForeignKey('laundries.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # من 1 إلى 5
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Review {self.rating} stars for {self.laundry.name}>'


class Notification(db.Model):
    """نموذج الإشعارات"""
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'))
    title = db.Column(db.String(100), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # العلاقات
    user = db.relationship('User', backref='notifications')
    order = db.relationship('Order', backref='notifications')
    
    def __repr__(self):
        return f'<Notification {self.title}>'
