from flask import Flask, render_template, redirect, url_for, flash, request, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Laundry, Service, Order, OrderItem, Review, Notification
from config import Config
from datetime import datetime
import random
import string
from geopy.distance import geodesic

app = Flask(__name__)
app.config.from_object(Config)

# تهيئة قاعدة البيانات
db.init_app(app)

# تهيئة نظام تسجيل الدخول
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'يرجى تسجيل الدخول للوصول إلى هذه الصفحة'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ==================== الصفحة الرئيسية ====================

@app.route('/')
def index():
    """الصفحة الرئيسية - عرض المغاسل القريبة"""
    # الحصول على موقع المستخدم (افتراضياً سكاكا)
    user_lat = float(request.args.get('lat', Config.DEFAULT_LATITUDE))
    user_lon = float(request.args.get('lon', Config.DEFAULT_LONGITUDE))
    
    # جلب جميع المغاسل النشطة
    laundries = Laundry.query.filter_by(is_active=True).all()
    
    # حساب المسافة وترتيب المغاسل
    laundries_with_distance = []
    for laundry in laundries:
        distance = geodesic(
            (user_lat, user_lon),
            (laundry.latitude, laundry.longitude)
        ).kilometers
        
        if distance <= Config.SEARCH_RADIUS_KM:
            laundries_with_distance.append({
                'laundry': laundry,
                'distance': round(distance, 2)
            })
    
    # ترتيب حسب المسافة
    laundries_with_distance.sort(key=lambda x: x['distance'])
    
    return render_template('index.html', 
                         laundries=laundries_with_distance,
                         user_lat=user_lat,
                         user_lon=user_lon)


# ==================== المصادقة ====================

@app.route('/register', methods=['GET', 'POST'])
def register():
    """صفحة التسجيل"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        phone = request.form.get('phone')
        user_type = request.form.get('user_type', 'customer')
        
        # التحقق من وجود المستخدم
        if User.query.filter_by(username=username).first():
            flash('اسم المستخدم موجود بالفعل', 'danger')
            return redirect(url_for('register'))
        
        if User.query.filter_by(email=email).first():
            flash('البريد الإلكتروني مسجل بالفعل', 'danger')
            return redirect(url_for('register'))
        
        # إنشاء مستخدم جديد
        user = User(
            username=username,
            email=email,
            phone=phone,
            user_type=user_type
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('تم التسجيل بنجاح! يمكنك الآن تسجيل الدخول', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """صفحة تسجيل الدخول"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            next_page = request.args.get('next')
            flash(f'مرحباً {user.username}!', 'success')
            return redirect(next_page or url_for('index'))
        else:
            flash('اسم المستخدم أو كلمة المرور غير صحيحة', 'danger')
    
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    """تسجيل الخروج"""
    logout_user()
    flash('تم تسجيل الخروج بنجاح', 'info')
    return redirect(url_for('index'))


# ==================== المغاسل ====================

@app.route('/laundry/<int:laundry_id>')
def laundry_detail(laundry_id):
    """صفحة تفاصيل المغسلة"""
    laundry = Laundry.query.get_or_404(laundry_id)
    services = Service.query.filter_by(laundry_id=laundry_id, is_available=True).all()
    reviews = Review.query.filter_by(laundry_id=laundry_id).order_by(Review.created_at.desc()).limit(10).all()
    
    return render_template('laundry_detail.html',
                         laundry=laundry,
                         services=services,
                         reviews=reviews)


@app.route('/laundry/<int:laundry_id>/review', methods=['POST'])
@login_required
def add_review(laundry_id):
    """إضافة تقييم للمغسلة"""
    if current_user.user_type != 'customer':
        flash('يمكن للعملاء فقط إضافة تقييمات', 'warning')
        return redirect(url_for('laundry_detail', laundry_id=laundry_id))
    
    rating = int(request.form.get('rating', 5))
    comment = request.form.get('comment', '')
    
    # التحقق من عدم وجود تقييم سابق
    existing_review = Review.query.filter_by(
        laundry_id=laundry_id,
        user_id=current_user.id
    ).first()
    
    if existing_review:
        flash('لقد قمت بتقييم هذه المغسلة من قبل', 'warning')
        return redirect(url_for('laundry_detail', laundry_id=laundry_id))
    
    review = Review(
        laundry_id=laundry_id,
        user_id=current_user.id,
        rating=rating,
        comment=comment
    )
    
    db.session.add(review)
    db.session.commit()
    
    flash('تم إضافة تقييمك بنجاح', 'success')
    return redirect(url_for('laundry_detail', laundry_id=laundry_id))


# ==================== الطلبات ====================

@app.route('/order/create/<int:laundry_id>', methods=['GET', 'POST'])
@login_required
def create_order(laundry_id):
    """إنشاء طلب جديد"""
    if current_user.user_type != 'customer':
        flash('يمكن للعملاء فقط إنشاء طلبات', 'warning')
        return redirect(url_for('index'))
    
    laundry = Laundry.query.get_or_404(laundry_id)
    services = Service.query.filter_by(laundry_id=laundry_id, is_available=True).all()
    
    if request.method == 'POST':
        # جمع بيانات الطلب
        selected_services = request.form.getlist('services[]')
        quantities = request.form.getlist('quantities[]')
        delivery_address = request.form.get('delivery_address')
        delivery_phone = request.form.get('delivery_phone')
        notes = request.form.get('notes', '')
        
        if not selected_services:
            flash('يرجى اختيار خدمة واحدة على الأقل', 'warning')
            return redirect(url_for('create_order', laundry_id=laundry_id))
        
        # إنشاء رقم الطلب
        order_number = generate_order_number()
        
        # حساب السعر الإجمالي
        total_price = 0
        order_items_data = []
        
        for service_id, quantity in zip(selected_services, quantities):
            service = Service.query.get(int(service_id))
            if service and int(quantity) > 0:
                subtotal = service.price * int(quantity)
                total_price += subtotal
                order_items_data.append({
                    'service': service,
                    'quantity': int(quantity),
                    'price': service.price
                })
        
        # إنشاء الطلب
        order = Order(
            order_number=order_number,
            customer_id=current_user.id,
            laundry_id=laundry_id,
            total_price=total_price,
            delivery_address=delivery_address,
            delivery_phone=delivery_phone,
            notes=notes,
            status='pending'
        )
        
        db.session.add(order)
        db.session.flush()  # للحصول على order.id
        
        # إضافة عناصر الطلب
        for item_data in order_items_data:
            order_item = OrderItem(
                order_id=order.id,
                service_id=item_data['service'].id,
                quantity=item_data['quantity'],
                price=item_data['price']
            )
            db.session.add(order_item)
        
        # إنشاء إشعار للعميل
        notification = Notification(
            user_id=current_user.id,
            order_id=order.id,
            title='تم إنشاء الطلب',
            message=f'تم إنشاء طلبك رقم {order_number} بنجاح'
        )
        db.session.add(notification)
        
        # إنشاء إشعار لصاحب المغسلة
        owner_notification = Notification(
            user_id=laundry.owner_id,
            order_id=order.id,
            title='طلب جديد',
            message=f'لديك طلب جديد رقم {order_number}'
        )
        db.session.add(owner_notification)
        
        db.session.commit()
        
        flash(f'تم إنشاء طلبك بنجاح! رقم الطلب: {order_number}', 'success')
        return redirect(url_for('order_detail', order_id=order.id))
    
    return render_template('create_order.html',
                         laundry=laundry,
                         services=services)


@app.route('/order/<int:order_id>')
@login_required
def order_detail(order_id):
    """صفحة تفاصيل الطلب"""
    order = Order.query.get_or_404(order_id)
    
    # التحقق من الصلاحية
    if current_user.id != order.customer_id and current_user.id != order.laundry.owner_id:
        flash('ليس لديك صلاحية لعرض هذا الطلب', 'danger')
        return redirect(url_for('index'))
    
    return render_template('order_detail.html', order=order)


@app.route('/my-orders')
@login_required
def my_orders():
    """صفحة طلباتي"""
    if current_user.user_type == 'customer':
        orders = Order.query.filter_by(customer_id=current_user.id).order_by(Order.created_at.desc()).all()
    else:
        # طلبات المغاسل التابعة للمستخدم
        laundry_ids = [l.id for l in current_user.laundries]
        orders = Order.query.filter(Order.laundry_id.in_(laundry_ids)).order_by(Order.created_at.desc()).all()
    
    return render_template('my_orders.html', orders=orders)


# ==================== لوحة تحكم المغسلة ====================

@app.route('/dashboard')
@login_required
def dashboard():
    """لوحة تحكم صاحب المغسلة"""
    if current_user.user_type != 'laundry_owner':
        flash('هذه الصفحة مخصصة لأصحاب المغاسل فقط', 'warning')
        return redirect(url_for('index'))
    
    laundries = Laundry.query.filter_by(owner_id=current_user.id).all()
    
    # إحصائيات
    total_orders = 0
    pending_orders = 0
    total_revenue = 0
    
    for laundry in laundries:
        laundry_orders = Order.query.filter_by(laundry_id=laundry.id).all()
        total_orders += len(laundry_orders)
        pending_orders += len([o for o in laundry_orders if o.status == 'pending'])
        total_revenue += sum(o.total_price for o in laundry_orders if o.status != 'cancelled')
    
    return render_template('dashboard.html',
                         laundries=laundries,
                         total_orders=total_orders,
                         pending_orders=pending_orders,
                         total_revenue=total_revenue)


@app.route('/dashboard/laundry/add', methods=['GET', 'POST'])
@login_required
def add_laundry():
    """إضافة مغسلة جديدة"""
    if current_user.user_type != 'laundry_owner':
        flash('هذه الصفحة مخصصة لأصحاب المغاسل فقط', 'warning')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        address = request.form.get('address')
        neighborhood = request.form.get('neighborhood')
        phone = request.form.get('phone')
        latitude = float(request.form.get('latitude', Config.DEFAULT_LATITUDE))
        longitude = float(request.form.get('longitude', Config.DEFAULT_LONGITUDE))
        working_hours = request.form.get('working_hours', '24 ساعة')
        
        laundry = Laundry(
            name=name,
            description=description,
            address=address,
            neighborhood=neighborhood,
            phone=phone,
            latitude=latitude,
            longitude=longitude,
            working_hours=working_hours,
            owner_id=current_user.id
        )
        
        db.session.add(laundry)
        db.session.commit()
        
        flash('تم إضافة المغسلة بنجاح', 'success')
        return redirect(url_for('dashboard'))
    
    return render_template('add_laundry.html')


@app.route('/dashboard/laundry/<int:laundry_id>/services', methods=['GET', 'POST'])
@login_required
def manage_services(laundry_id):
    """إدارة خدمات المغسلة"""
    laundry = Laundry.query.get_or_404(laundry_id)
    
    if laundry.owner_id != current_user.id:
        flash('ليس لديك صلاحية لإدارة هذه المغسلة', 'danger')
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        price = float(request.form.get('price'))
        unit = request.form.get('unit', 'قطعة')
        
        service = Service(
            laundry_id=laundry_id,
            name=name,
            description=description,
            price=price,
            unit=unit
        )
        
        db.session.add(service)
        db.session.commit()
        
        flash('تم إضافة الخدمة بنجاح', 'success')
        return redirect(url_for('manage_services', laundry_id=laundry_id))
    
    services = Service.query.filter_by(laundry_id=laundry_id).all()
    return render_template('manage_services.html', laundry=laundry, services=services)


@app.route('/dashboard/order/<int:order_id>/update-status', methods=['POST'])
@login_required
def update_order_status(order_id):
    """تحديث حالة الطلب"""
    order = Order.query.get_or_404(order_id)
    
    if order.laundry.owner_id != current_user.id:
        flash('ليس لديك صلاحية لتحديث هذا الطلب', 'danger')
        return redirect(url_for('dashboard'))
    
    new_status = request.form.get('status')
    order.status = new_status
    
    # تحديث التواريخ
    if new_status == 'confirmed':
        order.confirmed_at = datetime.utcnow()
    elif new_status == 'ready':
        order.ready_at = datetime.utcnow()
    elif new_status == 'delivered':
        order.delivered_at = datetime.utcnow()
    
    # إنشاء إشعار للعميل
    notification = Notification(
        user_id=order.customer_id,
        order_id=order.id,
        title='تحديث حالة الطلب',
        message=f'تم تحديث حالة طلبك رقم {order.order_number} إلى: {order.status_ar}'
    )
    db.session.add(notification)
    
    db.session.commit()
    
    flash('تم تحديث حالة الطلب بنجاح', 'success')
    return redirect(url_for('order_detail', order_id=order_id))


# ==================== الإشعارات ====================

@app.route('/notifications')
@login_required
def notifications():
    """صفحة الإشعارات"""
    user_notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    
    # تحديد جميع الإشعارات كمقروءة
    for notif in user_notifications:
        if not notif.is_read:
            notif.is_read = True
    db.session.commit()
    
    return render_template('notifications.html', notifications=user_notifications)


# ==================== API ====================

@app.route('/api/laundries')
def api_laundries():
    """API للحصول على المغاسل القريبة"""
    lat = float(request.args.get('lat', Config.DEFAULT_LATITUDE))
    lon = float(request.args.get('lon', Config.DEFAULT_LONGITUDE))
    
    laundries = Laundry.query.filter_by(is_active=True).all()
    
    result = []
    for laundry in laundries:
        distance = geodesic(
            (lat, lon),
            (laundry.latitude, laundry.longitude)
        ).kilometers
        
        if distance <= Config.SEARCH_RADIUS_KM:
            result.append({
                'id': laundry.id,
                'name': laundry.name,
                'address': laundry.address,
                'neighborhood': laundry.neighborhood,
                'latitude': laundry.latitude,
                'longitude': laundry.longitude,
                'distance': round(distance, 2),
                'rating': round(laundry.average_rating, 1),
                'reviews_count': laundry.total_reviews
            })
    
    result.sort(key=lambda x: x['distance'])
    return jsonify(result)


# ==================== دوال مساعدة ====================

def generate_order_number():
    """توليد رقم طلب فريد"""
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_str = ''.join(random.choices(string.digits, k=4))
    return f'ORD-{timestamp}-{random_str}'


# ==================== معالجة الأخطاء ====================

@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500


# ==================== تهيئة قاعدة البيانات ====================

@app.cli.command()
def init_db():
    """تهيئة قاعدة البيانات"""
    db.create_all()
    print('تم إنشاء قاعدة البيانات بنجاح')


@app.cli.command()
def seed_db():
    """ملء قاعدة البيانات ببيانات تجريبية"""
    # إنشاء مستخدمين تجريبيين
    customer = User(username='customer1', email='customer@test.com', user_type='customer', phone='0501234567')
    customer.set_password('password')
    
    owner = User(username='owner1', email='owner@test.com', user_type='laundry_owner', phone='0507654321')
    owner.set_password('password')
    
    db.session.add(customer)
    db.session.add(owner)
    db.session.commit()
    
    # إنشاء مغاسل تجريبية (بناءً على الصور المرفقة)
    laundries_data = [
        {
            'name': 'مغسلة العزيزية',
            'neighborhood': 'حي العزيزية',
            'address': 'سكاكا، حي العزيزية',
            'latitude': 29.9533,
            'longitude': 40.2064,
            'phone': '0501111111'
        },
        {
            'name': 'مغسلة الفهد الذكية',
            'neighborhood': 'حي الصالحية',
            'address': 'سكاكا، حي الصالحية',
            'latitude': 29.9633,
            'longitude': 40.2164,
            'phone': '0502222222'
        },
        {
            'name': 'مغسلة النظافة',
            'neighborhood': 'حي المحمدية',
            'address': 'سكاكا، حي المحمدية',
            'latitude': 29.9433,
            'longitude': 40.1964,
            'phone': '0503333333'
        }
    ]
    
    for data in laundries_data:
        laundry = Laundry(
            name=data['name'],
            neighborhood=data['neighborhood'],
            address=data['address'],
            latitude=data['latitude'],
            longitude=data['longitude'],
            phone=data['phone'],
            working_hours='24 ساعة',
            owner_id=owner.id,
            description='خدمة غسيل وكي احترافية - نستلم ونعيد لك نظيفاً'
        )
        db.session.add(laundry)
        db.session.flush()
        
        # إضافة خدمات
        services = [
            {'name': 'غسيل + كي', 'price': 13.0, 'unit': 'قطعة'},
            {'name': 'غسيل فقط', 'price': 9.0, 'unit': 'قطعة'},
            {'name': 'كي فقط', 'price': 7.0, 'unit': 'قطعة'}
        ]
        
        for service_data in services:
            service = Service(
                laundry_id=laundry.id,
                name=service_data['name'],
                price=service_data['price'],
                unit=service_data['unit'],
                description=f'خدمة {service_data["name"]} بجودة عالية'
            )
            db.session.add(service)
    
    db.session.commit()
    print('تم ملء قاعدة البيانات ببيانات تجريبية')


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
