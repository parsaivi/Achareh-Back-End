from rest_framework import serializers
from django.contrib.auth import authenticate
from django.db.models import Avg, Count
from .models import User, Advertisement, ContractorRequest, Review, Ticket, ContractorSchedule


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'phone', 'password', 'password_confirm', 'first_name', 'last_name']
        extra_kwargs = {
            'email': {'required': True},
        }
    
    def validate(self, data):
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'رمز عبور و تکرار آن مطابقت ندارند'})
        return data
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserLoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(help_text="نام کاربری، ایمیل یا شماره تماس")
    password = serializers.CharField(write_only=True)
    
    def validate(self, data):
        identifier = data.get('identifier')
        password = data.get('password')
        
        user = None
        if '@' in identifier:
            try:
                user_obj = User.objects.get(email=identifier)
                user = authenticate(username=user_obj.username, password=password)
            except User.DoesNotExist:
                pass
        elif identifier.isdigit():
            try:
                user_obj = User.objects.get(phone=identifier)
                user = authenticate(username=user_obj.username, password=password)
            except User.DoesNotExist:
                pass
        else:
            user = authenticate(username=identifier, password=password)
        
        if not user:
            raise serializers.ValidationError({'detail': 'اطلاعات ورود نامعتبر است'})
        
        if not user.is_active:
            raise serializers.ValidationError({'detail': 'حساب کاربری غیرفعال است'})
        
        data['user'] = user
        return data


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'phone', 'first_name', 'last_name', 'role', 'date_joined']
        read_only_fields = ['id', 'date_joined']


class UserPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'role', 'date_joined']


class ContractorProfileSerializer(serializers.ModelSerializer):
    completed_ads_count = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    reviews_count = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'role', 'date_joined', 
                  'completed_ads_count', 'average_rating', 'reviews_count']
    
    def get_completed_ads_count(self, obj):
        return obj.assigned_advertisements.filter(status=Advertisement.STATUS_DONE).count()
    
    def get_average_rating(self, obj):
        avg = obj.received_reviews.aggregate(avg=Avg('rating'))['avg']
        return round(avg, 2) if avg else 0
    
    def get_reviews_count(self, obj):
        return obj.received_reviews.count()


class CustomerProfileSerializer(serializers.ModelSerializer):
    ads_count = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'role', 'date_joined', 'ads_count']
    
    def get_ads_count(self, obj):
        return obj.created_advertisements.count()


class RoleUpdateSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=User.ROLE_CHOICES)
    
    def validate_role(self, value):
        user = self.context.get('request').user
        target_user = self.context.get('target_user')
        
        if value == User.ROLE_SUPPORT and not user.is_admin_user:
            raise serializers.ValidationError('فقط مدیر سامانه می‌تواند نقش پشتیبان بدهد')
        
        if value == User.ROLE_CONTRACTOR and not (user.is_admin_user or user.is_support):
            raise serializers.ValidationError('فقط مدیر سامانه یا پشتیبان می‌تواند نقش پیمانکار بدهد')
        
        return value


class AdvertisementSerializer(serializers.ModelSerializer):
    creator = UserPublicSerializer(read_only=True)
    contractor = UserPublicSerializer(read_only=True)
    requests_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Advertisement
        fields = ['id', 'title', 'description', 'category', 'status', 'creator', 
                  'contractor', 'execution_time', 'execution_location', 
                  'contractor_completed', 'created_at', 'updated_at', 'requests_count']
        read_only_fields = ['id', 'creator', 'contractor', 'status', 'contractor_completed', 
                           'created_at', 'updated_at']
    
    def get_requests_count(self, obj):
        return obj.contractor_requests.filter(status=ContractorRequest.STATUS_PENDING).count()


class AdvertisementCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Advertisement
        fields = ['id', 'title', 'description', 'category']
    
    def create(self, validated_data):
        validated_data['creator'] = self.context['request'].user
        validated_data['status'] = Advertisement.STATUS_OPEN
        return super().create(validated_data)


class ContractorRequestSerializer(serializers.ModelSerializer):
    contractor = UserPublicSerializer(read_only=True)
    advertisement_title = serializers.CharField(source='advertisement.title', read_only=True)
    
    class Meta:
        model = ContractorRequest
        fields = ['id', 'advertisement', 'advertisement_title', 'contractor', 'status', 'message', 'created_at']
        read_only_fields = ['id', 'contractor', 'status', 'created_at']


class ContractorRequestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractorRequest
        fields = ['id', 'advertisement', 'message']
    
    def validate_advertisement(self, value):
        if value.status != Advertisement.STATUS_OPEN:
            raise serializers.ValidationError('فقط می‌توان برای آگهی‌های باز درخواست ارسال کرد')
        return value
    
    def validate(self, data):
        user = self.context['request'].user
        if ContractorRequest.objects.filter(
            advertisement=data['advertisement'], 
            contractor=user,
            status__in=[ContractorRequest.STATUS_PENDING, ContractorRequest.STATUS_ACCEPTED]
        ).exists():
            raise serializers.ValidationError({'advertisement': 'شما قبلاً برای این آگهی درخواست داده‌اید'})
        return data
    
    def create(self, validated_data):
        validated_data['contractor'] = self.context['request'].user
        return super().create(validated_data)


class ReviewSerializer(serializers.ModelSerializer):
    reviewer = UserPublicSerializer(read_only=True)
    
    class Meta:
        model = Review
        fields = ['id', 'advertisement', 'contractor', 'reviewer', 'rating', 'comment', 'created_at']
        read_only_fields = ['id', 'reviewer', 'contractor', 'created_at']


class ReviewCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Review
        fields = ['id', 'advertisement', 'rating', 'comment']
    
    def validate_advertisement(self, value):
        if value.status != Advertisement.STATUS_DONE:
            raise serializers.ValidationError('فقط می‌توان برای آگهی‌های انجام شده نظر ثبت کرد')
        
        user = self.context['request'].user
        if value.creator != user:
            raise serializers.ValidationError('فقط ایجادکننده آگهی می‌تواند نظر ثبت کند')
        
        if not value.contractor:
            raise serializers.ValidationError('این آگهی پیمانکار ندارد')
        
        return value
    
    def validate(self, data):
        user = self.context['request'].user
        if Review.objects.filter(advertisement=data['advertisement'], reviewer=user).exists():
            raise serializers.ValidationError({'advertisement': 'شما قبلاً برای این آگهی نظر ثبت کرده‌اید'})
        return data
    
    def create(self, validated_data):
        ad = validated_data['advertisement']
        validated_data['reviewer'] = self.context['request'].user
        validated_data['contractor'] = ad.contractor
        return super().create(validated_data)


class TicketSerializer(serializers.ModelSerializer):
    creator = UserPublicSerializer(read_only=True)
    responder = UserPublicSerializer(read_only=True)
    
    class Meta:
        model = Ticket
        fields = ['id', 'title', 'message', 'status', 'creator', 'advertisement', 
                  'response', 'responder', 'created_at', 'updated_at']
        read_only_fields = ['id', 'creator', 'status', 'response', 'responder', 'created_at', 'updated_at']


class TicketCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = ['id', 'title', 'message', 'advertisement']
    
    def create(self, validated_data):
        validated_data['creator'] = self.context['request'].user
        return super().create(validated_data)


class TicketResponseSerializer(serializers.Serializer):
    response = serializers.CharField()
    
    def validate(self, data):
        ticket = self.context.get('ticket')
        if ticket.status == Ticket.STATUS_CLOSED:
            raise serializers.ValidationError({'detail': 'این تیکت بسته شده است'})
        return data


class ContractorScheduleSerializer(serializers.ModelSerializer):
    advertisement_title = serializers.CharField(source='advertisement.title', read_only=True)
    
    class Meta:
        model = ContractorSchedule
        fields = ['id', 'advertisement', 'advertisement_title', 'start_time', 'end_time', 'location', 'created_at']
        read_only_fields = ['id', 'created_at']
    
    def validate(self, data):
        user = self.context['request'].user
        ad = data.get('advertisement')
        start = data.get('start_time')
        end = data.get('end_time')
        
        if ad.contractor != user:
            raise serializers.ValidationError({'advertisement': 'این آگهی به شما تخصیص داده نشده است'})
        
        if ad.status != Advertisement.STATUS_ASSIGNED:
            raise serializers.ValidationError({'advertisement': 'آگهی باید در وضعیت تخصیص شده باشد'})
        
        if start >= end:
            raise serializers.ValidationError({'end_time': 'زمان پایان باید بعد از زمان شروع باشد'})
        
        instance_id = self.instance.id if self.instance else None
        conflicting = ContractorSchedule.objects.filter(
            contractor=user,
            start_time__lt=end,
            end_time__gt=start
        ).exclude(id=instance_id)
        
        if conflicting.exists():
            raise serializers.ValidationError({'start_time': 'تداخل زمانی با برنامه‌های دیگر وجود دارد'})
        
        return data
    
    def create(self, validated_data):
        validated_data['contractor'] = self.context['request'].user
        return super().create(validated_data)


class AssignContractorSerializer(serializers.Serializer):
    contractor_request_id = serializers.IntegerField()
    
    def validate_contractor_request_id(self, value):
        try:
            request = ContractorRequest.objects.get(id=value)
        except ContractorRequest.DoesNotExist:
            raise serializers.ValidationError('درخواست یافت نشد')
        
        if request.status != ContractorRequest.STATUS_PENDING:
            raise serializers.ValidationError('این درخواست در انتظار نیست')
        
        ad = self.context.get('advertisement')
        if request.advertisement != ad:
            raise serializers.ValidationError('این درخواست متعلق به این آگهی نیست')
        
        self.context['contractor_request'] = request
        return value


class ContractorListSerializer(serializers.ModelSerializer):
    completed_ads_count = serializers.IntegerField(read_only=True)
    average_rating = serializers.FloatField(read_only=True)
    reviews_count = serializers.IntegerField(read_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'date_joined',
                  'completed_ads_count', 'average_rating', 'reviews_count']
