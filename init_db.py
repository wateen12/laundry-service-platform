#!/usr/bin/env python3
"""
سكريبت لتهيئة قاعدة البيانات وملؤها ببيانات تجريبية
"""

from app import app, db
from models import User, Laundry, Service

def init_database():
    """تهيئة قاعدة البيانات وإنشاء البيانات التجريبية"""
    with app.app_context():
        # إنشاء الجداول
        db.create_all()
        print("✓ تم إنشاء جداول قاعدة البيانات")
        
        # التحقق من وجود بيانات
        if User.query.first():
            print("✓ البيانات موجودة بالفعل")
            return
        
        # إنشاء مستخدمين تجريبيين
        customer = User(
            username='customer1',
            email='customer@test.com',
            user_type='customer',
            phone='0501234567'
        )
        customer.set_password('password')
        
        owner = User(
            username='owner1',
            email='owner@test.com',
            user_type='laundry_owner',
            phone='0507654321'
        )
        owner.set_password('password')
        
        db.session.add(customer)
        db.session.add(owner)
        db.session.commit()
        print("✓ تم إنشاء المستخدمين التجريبيين")
        
        # إنشاء مغاسل تجريبية
        laundries_data = [
            {
                'name': 'مغسلة الفهد الذكية',
                'neighborhood': 'حي الصالحية',
                'address': 'سكاكا، حي الصالحية',
                'latitude': 29.9633,
                'longitude': 40.2164,
                'phone': '0502222222'
            },
            {
                'name': 'مغسلة قفعات الصافون',
                'neighborhood': 'حي الصافون',
                'address': 'سكاكا، حي الصافون',
                'latitude': 29.9433,
                'longitude': 40.1964,
                'phone': '0503333333'
            },
            {
                'name': 'مغسلة النظافة',
                'neighborhood': 'حي المحمدية',
                'address': 'سكاكا، حي المحمدية',
                'latitude': 29.9533,
                'longitude': 40.2264,
                'phone': '0504444444'
            },
            {
                'name': 'مغاسل اشعة الشمس الحديثة',
                'neighborhood': 'حي الطوير',
                'address': 'سكاكا، حي الطوير',
                'latitude': 29.9733,
                'longitude': 40.2064,
                'phone': '0505555555'
            },
            {
                'name': 'مغسلة بهجة الجوف',
                'neighborhood': 'حي السوق',
                'address': 'سكاكا، حي السوق',
                'latitude': 29.9333,
                'longitude': 40.2164,
                'phone': '0506666666'
            },
            {
                'name': 'مغسلة هام',
                'neighborhood': 'حي الروضة',
                'address': 'سكاكا، حي الروضة',
                'latitude': 29.9633,
                'longitude': 40.1864,
                'phone': '0507777777'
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
                {
                    'name': 'غسيل + كي',
                    'price': 13.0,
                    'unit': 'قطعة',
                    'description': 'خدمة غسيل وكي احترافية'
                },
                {
                    'name': 'غسيل فقط',
                    'price': 9.0,
                    'unit': 'قطعة',
                    'description': 'خدمة غسيل بجودة عالية'
                },
                {
                    'name': 'كي فقط',
                    'price': 7.0,
                    'unit': 'قطعة',
                    'description': 'خدمة كي احترافية'
                }
            ]
            
            for service_data in services:
                service = Service(
                    laundry_id=laundry.id,
                    name=service_data['name'],
                    price=service_data['price'],
                    unit=service_data['unit'],
                    description=service_data['description']
                )
                db.session.add(service)
        
        db.session.commit()
        print("✓ تم إنشاء المغاسل والخدمات التجريبية")
        print("\n✅ تم إنشاء قاعدة البيانات بنجاح!")

if __name__ == '__main__':
    init_database()
