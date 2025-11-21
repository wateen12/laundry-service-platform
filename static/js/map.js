// نظام تحديد الموقع وعرض المغاسل على الخريطة

let userLocation = {
    lat: 29.9533,  // موقع سكاكا الافتراضي
    lon: 40.2064
};

// الحصول على موقع المستخدم الحالي
function getUserLocation() {
    if (navigator.geolocation) {
        navigator.geolocation.getCurrentPosition(
            function(position) {
                userLocation.lat = position.coords.latitude;
                userLocation.lon = position.coords.longitude;
                
                console.log('تم الحصول على موقع المستخدم:', userLocation);
                
                // تحديث الصفحة بالموقع الجديد
                updateLaundries();
            },
            function(error) {
                console.warn('لم يتم السماح بالوصول للموقع، استخدام الموقع الافتراضي');
                console.error(error);
            }
        );
    } else {
        console.warn('المتصفح لا يدعم تحديد الموقع');
    }
}

// تحديث قائمة المغاسل بناءً على الموقع
function updateLaundries() {
    const url = `/api/laundries?lat=${userLocation.lat}&lon=${userLocation.lon}`;
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            console.log('المغاسل القريبة:', data);
            // يمكن تحديث واجهة المستخدم هنا
        })
        .catch(error => {
            console.error('خطأ في جلب المغاسل:', error);
        });
}

// حساب المسافة بين نقطتين (Haversine formula)
function calculateDistance(lat1, lon1, lat2, lon2) {
    const R = 6371; // نصف قطر الأرض بالكيلومترات
    const dLat = toRad(lat2 - lat1);
    const dLon = toRad(lon2 - lon1);
    
    const a = Math.sin(dLat/2) * Math.sin(dLat/2) +
              Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) *
              Math.sin(dLon/2) * Math.sin(dLon/2);
    
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
    const distance = R * c;
    
    return distance.toFixed(2);
}

function toRad(degrees) {
    return degrees * Math.PI / 180;
}

// تهيئة عند تحميل الصفحة
document.addEventListener('DOMContentLoaded', function() {
    // طلب موقع المستخدم
    const locationBtn = document.getElementById('getLocationBtn');
    if (locationBtn) {
        locationBtn.addEventListener('click', getUserLocation);
    }
});
