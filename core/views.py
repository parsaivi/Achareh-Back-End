from rest_framework import generics, status, viewsets, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authtoken.models import Token
from django.db.models import Avg, Count, Q
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample
from drf_spectacular.types import OpenApiTypes

from .models import User, Advertisement, ContractorRequest, Review, Ticket, ContractorSchedule
from .serializers import (
    UserRegistrationSerializer, UserLoginSerializer, UserSerializer, UserPublicSerializer,
    ContractorProfileSerializer, CustomerProfileSerializer, RoleUpdateSerializer,
    AdvertisementSerializer, AdvertisementCreateSerializer,
    ContractorRequestSerializer, ContractorRequestCreateSerializer,
    ReviewSerializer, ReviewCreateSerializer,
    TicketSerializer, TicketCreateSerializer, TicketResponseSerializer,
    ContractorScheduleSerializer, AssignContractorSerializer, ContractorListSerializer
)
from .permissions import (
    IsCustomer, IsContractor, IsSupport, IsAdminUser, IsSupportOrAdmin,
    IsOwnerOrSupportOrAdmin, IsAdvertisementOwner, IsTicketOwnerOrSupport,
    CanViewAdvertisement, CanRespondToTicket, IsCustomerOrContractor
)


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [AllowAny]
    
    @extend_schema(
        summary="ثبت‌نام کاربر جدید",
        description="ایجاد حساب کاربری جدید با اطلاعات اولیه",
        examples=[
            OpenApiExample(
                'درخواست نمونه',
                value={
                    'username': 'user123',
                    'email': 'user@example.com',
                    'phone': '09121234567',
                    'password': 'mypassword123',
                    'password_confirm': 'mypassword123',
                    'first_name': 'علی',
                    'last_name': 'احمدی'
                },
                request_only=True
            ),
            OpenApiExample(
                'پاسخ نمونه',
                value={
                    'id': 1,
                    'username': 'user123',
                    'email': 'user@example.com',
                    'phone': '09121234567',
                    'first_name': 'علی',
                    'last_name': 'احمدی'
                },
                response_only=True
            )
        ]
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class LoginView(APIView):
    permission_classes = [AllowAny]
    serializer_class = UserLoginSerializer
    
    @extend_schema(
        summary="ورود به سامانه",
        description="ورود با نام کاربری، ایمیل یا شماره تماس به همراه رمز عبور",
        request=UserLoginSerializer,
        examples=[
            OpenApiExample(
                'ورود با نام کاربری',
                value={'identifier': 'user123', 'password': 'mypassword123'},
                request_only=True
            ),
            OpenApiExample(
                'ورود با ایمیل',
                value={'identifier': 'user@example.com', 'password': 'mypassword123'},
                request_only=True
            ),
            OpenApiExample(
                'ورود با شماره تماس',
                value={'identifier': '09121234567', 'password': 'mypassword123'},
                request_only=True
            ),
            OpenApiExample(
                'پاسخ موفق',
                value={
                    'token': 'abc123...',
                    'user': {
                        'id': 1,
                        'username': 'user123',
                        'email': 'user@example.com',
                        'role': 'customer'
                    }
                },
                response_only=True
            )
        ],
        responses={200: dict}
    )
    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        token, _ = Token.objects.get_or_create(user=user)
        return Response({
            'token': token.key,
            'user': UserSerializer(user).data
        })


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        summary="خروج از سامانه",
        description="حذف توکن و خروج از حساب کاربری",
        responses={200: dict}
    )
    def post(self, request):
        request.user.auth_token.delete()
        return Response({'detail': 'با موفقیت خارج شدید'})


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    
    def get_object(self):
        return self.request.user
    
    @extend_schema(summary="مشاهده پروفایل", description="دریافت اطلاعات پروفایل کاربر جاری")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
    
    @extend_schema(summary="ویرایش پروفایل", description="ویرایش اطلاعات پروفایل کاربر جاری")
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)
    
    @extend_schema(summary="ویرایش جزئی پروفایل", description="ویرایش بخشی از اطلاعات پروفایل")
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)


class UserRoleUpdateView(APIView):
    permission_classes = [IsSupportOrAdmin]
    
    @extend_schema(
        summary="تغییر نقش کاربر",
        description="تغییر نقش کاربر توسط پشتیبان یا مدیر. نقش پشتیبان فقط توسط مدیر قابل تخصیص است.",
        request=RoleUpdateSerializer,
        examples=[
            OpenApiExample(
                'تغییر به پیمانکار',
                value={'role': 'contractor'},
                request_only=True
            )
        ],
        responses={200: UserSerializer}
    )
    def post(self, request, user_id):
        try:
            target_user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'detail': 'کاربر یافت نشد'}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = RoleUpdateSerializer(
            data=request.data, 
            context={'request': request, 'target_user': target_user}
        )
        serializer.is_valid(raise_exception=True)
        target_user.role = serializer.validated_data['role']
        target_user.save()
        return Response(UserSerializer(target_user).data)


class ContractorListView(generics.ListAPIView):
    serializer_class = ContractorListSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    ordering_fields = ['average_rating', 'reviews_count', 'completed_ads_count']
    ordering = ['-average_rating']
    
    def get_queryset(self):
        queryset = User.objects.filter(role=User.ROLE_CONTRACTOR).annotate(
            completed_ads_count=Count(
                'assigned_advertisements',
                filter=Q(assigned_advertisements__status=Advertisement.STATUS_DONE)
            ),
            average_rating=Avg('received_reviews__rating'),
            reviews_count=Count('received_reviews')
        )
        
        min_rating = self.request.query_params.get('min_rating')
        if min_rating:
            queryset = queryset.filter(average_rating__gte=float(min_rating))
        
        min_reviews = self.request.query_params.get('min_reviews')
        if min_reviews:
            queryset = queryset.filter(reviews_count__gte=int(min_reviews))
        
        return queryset
    
    @extend_schema(
        summary="لیست پیمانکاران",
        description="لیست پیمانکاران با قابلیت فیلتر و مرتب‌سازی بر اساس امتیاز و تعداد نظرات",
        parameters=[
            OpenApiParameter(
                name='min_rating',
                type=OpenApiTypes.FLOAT,
                description='حداقل میانگین امتیاز'
            ),
            OpenApiParameter(
                name='min_reviews',
                type=OpenApiTypes.INT,
                description='حداقل تعداد نظرات'
            ),
            OpenApiParameter(
                name='ordering',
                type=OpenApiTypes.STR,
                description='مرتب‌سازی: average_rating, reviews_count, completed_ads_count'
            )
        ]
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class ContractorProfileView(generics.RetrieveAPIView):
    queryset = User.objects.filter(role=User.ROLE_CONTRACTOR)
    serializer_class = ContractorProfileSerializer
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        summary="مشاهده پروفایل پیمانکار",
        description="مشاهده اطلاعات پیمانکار شامل تعداد کارها، میانگین امتیاز و تعداد نظرات"
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class ContractorReviewsView(generics.ListAPIView):
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        contractor_id = self.kwargs['pk']
        queryset = Review.objects.filter(contractor_id=contractor_id)
        
        rating = self.request.query_params.get('rating')
        if rating:
            queryset = queryset.filter(rating=int(rating))
        
        return queryset
    
    @extend_schema(
        summary="نظرات پیمانکار",
        description="لیست نظرات ثبت شده برای پیمانکار با قابلیت فیلتر بر اساس امتیاز",
        parameters=[
            OpenApiParameter(
                name='rating',
                type=OpenApiTypes.INT,
                description='فیلتر بر اساس امتیاز (1-5)'
            )
        ]
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class CustomerProfileView(generics.RetrieveAPIView):
    queryset = User.objects.filter(role=User.ROLE_CUSTOMER)
    serializer_class = CustomerProfileSerializer
    permission_classes = [IsAuthenticated]
    
    @extend_schema(
        summary="مشاهده پروفایل مشتری",
        description="مشاهده اطلاعات مشتری شامل تعداد آگهی‌ها"
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class CustomerAdvertisementsView(generics.ListAPIView):
    serializer_class = AdvertisementSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        customer_id = self.kwargs['pk']
        user = self.request.user
        queryset = Advertisement.objects.filter(creator_id=customer_id)
        
        if not (user.is_support or user.is_admin_user):
            if user.id != int(customer_id):
                queryset = queryset.exclude(status=Advertisement.STATUS_CANCELLED)
        
        return queryset
    
    @extend_schema(summary="آگهی‌های مشتری", description="لیست آگهی‌های ثبت شده توسط مشتری")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


class AdvertisementViewSet(viewsets.ModelViewSet):
    queryset = Advertisement.objects.all()
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'category']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'updated_at']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return AdvertisementCreateSerializer
        return AdvertisementSerializer
    
    def get_queryset(self):
        user = self.request.user
        queryset = Advertisement.objects.all()
        
        if not (user.is_support or user.is_admin_user):
            queryset = queryset.exclude(
                ~Q(creator=user),
                status=Advertisement.STATUS_CANCELLED
            )
        
        return queryset
    
    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsCustomer()]
        if self.action in ['update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsOwnerOrSupportOrAdmin()]
        return [IsAuthenticated()]
    
    @extend_schema(
        summary="لیست آگهی‌ها",
        description="لیست همه آگهی‌ها با قابلیت فیلتر و جستجو"
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @extend_schema(
        summary="ایجاد آگهی جدید",
        description="ایجاد آگهی جدید توسط مشتری",
        examples=[
            OpenApiExample(
                'درخواست نمونه',
                value={
                    'title': 'نظافت منزل',
                    'description': 'نظافت آپارتمان 100 متری',
                    'category': 'نظافت'
                },
                request_only=True
            )
        ]
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)
    
    @extend_schema(summary="جزئیات آگهی", description="مشاهده جزئیات یک آگهی")
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)
    
    @extend_schema(summary="ویرایش آگهی", description="ویرایش آگهی توسط ایجادکننده")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)
    
    @extend_schema(summary="ویرایش جزئی آگهی", description="ویرایش بخشی از آگهی")
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)
    
    @extend_schema(summary="حذف آگهی", description="حذف آگهی توسط ایجادکننده، پشتیبان یا مدیر")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)
    
    @extend_schema(
        summary="انتخاب پیمانکار",
        description="انتخاب یک پیمانکار از بین درخواست‌دهندگان توسط مشتری",
        request=AssignContractorSerializer,
        examples=[
            OpenApiExample(
                'درخواست نمونه',
                value={'contractor_request_id': 1},
                request_only=True
            )
        ]
    )
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def assign_contractor(self, request, pk=None):
        ad = self.get_object()
        
        if ad.creator != request.user:
            return Response(
                {'detail': 'فقط ایجادکننده آگهی می‌تواند پیمانکار انتخاب کند'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if ad.status != Advertisement.STATUS_OPEN:
            return Response(
                {'detail': 'فقط آگهی‌های باز قابل تخصیص هستند'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = AssignContractorSerializer(
            data=request.data,
            context={'advertisement': ad}
        )
        serializer.is_valid(raise_exception=True)
        
        contractor_request = serializer.context['contractor_request']
        contractor_request.status = ContractorRequest.STATUS_ACCEPTED
        contractor_request.save()
        
        ContractorRequest.objects.filter(
            advertisement=ad,
            status=ContractorRequest.STATUS_PENDING
        ).exclude(id=contractor_request.id).update(status=ContractorRequest.STATUS_REJECTED)
        
        ad.contractor = contractor_request.contractor
        ad.status = Advertisement.STATUS_ASSIGNED
        ad.save()
        
        return Response(AdvertisementSerializer(ad).data)
    
    @extend_schema(
        summary="اعلام پایان کار",
        description="اعلام پایان کار توسط پیمانکار"
    )
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsContractor])
    def complete_work(self, request, pk=None):
        ad = self.get_object()
        
        if ad.contractor != request.user:
            return Response(
                {'detail': 'شما پیمانکار این آگهی نیستید'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if ad.status != Advertisement.STATUS_ASSIGNED:
            return Response(
                {'detail': 'وضعیت آگهی باید تخصیص شده باشد'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        ad.contractor_completed = True
        ad.save()
        
        return Response({'detail': 'پایان کار اعلام شد. در انتظار تایید مشتری'})
    
    @extend_schema(
        summary="تایید پایان کار",
        description="تایید پایان کار توسط مشتری"
    )
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def confirm_completion(self, request, pk=None):
        ad = self.get_object()
        
        if ad.creator != request.user:
            return Response(
                {'detail': 'فقط ایجادکننده آگهی می‌تواند پایان کار را تایید کند'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if ad.status != Advertisement.STATUS_ASSIGNED:
            return Response(
                {'detail': 'وضعیت آگهی باید تخصیص شده باشد'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not ad.contractor_completed:
            return Response(
                {'detail': 'پیمانکار هنوز پایان کار را اعلام نکرده است'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        ad.status = Advertisement.STATUS_DONE
        ad.save()
        
        return Response({'detail': 'پایان کار تایید شد'})
    
    @extend_schema(
        summary="لغو آگهی",
        description="لغو آگهی توسط مشتری قبل از اتمام کار"
    )
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def cancel(self, request, pk=None):
        ad = self.get_object()
        
        if ad.creator != request.user:
            return Response(
                {'detail': 'فقط ایجادکننده آگهی می‌تواند آن را لغو کند'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if ad.status == Advertisement.STATUS_DONE:
            return Response(
                {'detail': 'آگهی انجام شده قابل لغو نیست'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        ad.status = Advertisement.STATUS_CANCELLED
        ad.save()
        
        return Response({'detail': 'آگهی لغو شد'})
    
    @extend_schema(
        summary="لیست درخواست‌های پیمانکاران",
        description="مشاهده لیست پیمانکارانی که برای آگهی درخواست داده‌اند"
    )
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def requests(self, request, pk=None):
        ad = self.get_object()
        
        if ad.creator != request.user and not (request.user.is_support or request.user.is_admin_user):
            return Response(
                {'detail': 'دسترسی غیرمجاز'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        requests = ad.contractor_requests.filter(status=ContractorRequest.STATUS_PENDING)
        serializer = ContractorRequestSerializer(requests, many=True)
        return Response(serializer.data)


class ContractorRequestViewSet(viewsets.ModelViewSet):
    queryset = ContractorRequest.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ContractorRequestCreateSerializer
        return ContractorRequestSerializer
    
    def get_queryset(self):
        user = self.request.user
        if user.is_contractor:
            return ContractorRequest.objects.filter(contractor=user)
        if user.is_customer:
            return ContractorRequest.objects.filter(advertisement__creator=user)
        if user.is_support or user.is_admin_user:
            return ContractorRequest.objects.all()
        return ContractorRequest.objects.none()
    
    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsContractor()]
        return [IsAuthenticated()]
    
    @extend_schema(
        summary="لیست درخواست‌های کار",
        description="لیست درخواست‌های کار (برای پیمانکار: درخواست‌های خودش، برای مشتری: درخواست‌ها برای آگهی‌هایش)"
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @extend_schema(
        summary="ارسال درخواست کار",
        description="ارسال درخواست برای انجام کار یک آگهی باز",
        examples=[
            OpenApiExample(
                'درخواست نمونه',
                value={
                    'advertisement': 1,
                    'message': 'من آماده انجام این کار هستم'
                },
                request_only=True
            )
        ]
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)
    
    @extend_schema(
        summary="لغو درخواست کار",
        description="لغو درخواست کار توسط پیمانکار"
    )
    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated, IsContractor])
    def cancel(self, request, pk=None):
        obj = self.get_object()
        
        if obj.contractor != request.user:
            return Response(
                {'detail': 'شما نمی‌توانید این درخواست را لغو کنید'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if obj.status != ContractorRequest.STATUS_PENDING:
            return Response(
                {'detail': 'فقط درخواست‌های در انتظار قابل لغو هستند'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        obj.status = ContractorRequest.STATUS_CANCELLED
        obj.save()
        
        return Response({'detail': 'درخواست لغو شد'})


class ReviewViewSet(viewsets.ModelViewSet):
    queryset = Review.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ReviewCreateSerializer
        return ReviewSerializer
    
    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsCustomer()]
        if self.action in ['update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsSupportOrAdmin()]
        return [IsAuthenticated()]
    
    @extend_schema(summary="لیست نظرات", description="لیست همه نظرات")
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @extend_schema(
        summary="ثبت نظر و امتیاز",
        description="ثبت نظر و امتیاز برای پیمانکار پس از اتمام کار",
        examples=[
            OpenApiExample(
                'درخواست نمونه',
                value={
                    'advertisement': 1,
                    'rating': 5,
                    'comment': 'کار عالی انجام شد'
                },
                request_only=True
            )
        ]
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)


class TicketViewSet(viewsets.ModelViewSet):
    queryset = Ticket.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return TicketCreateSerializer
        return TicketSerializer
    
    def get_queryset(self):
        user = self.request.user
        if user.is_support or user.is_admin_user:
            return Ticket.objects.all()
        return Ticket.objects.filter(creator=user)
    
    def get_permissions(self):
        if self.action in ['update', 'partial_update']:
            return [IsAuthenticated(), IsTicketOwnerOrSupport()]
        if self.action == 'destroy':
            return [IsAuthenticated(), IsSupportOrAdmin()]
        return [IsAuthenticated()]
    
    @extend_schema(summary="لیست تیکت‌ها", description="لیست تیکت‌های کاربر یا همه تیکت‌ها (برای پشتیبان)")
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @extend_schema(
        summary="ثبت تیکت",
        description="ثبت تیکت جدید برای پشتیبانی",
        examples=[
            OpenApiExample(
                'درخواست نمونه',
                value={
                    'title': 'مشکل در ثبت آگهی',
                    'message': 'نمی‌توانم آگهی جدید ثبت کنم',
                    'advertisement': 1
                },
                request_only=True
            )
        ]
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)
    
    @extend_schema(
        summary="پاسخ به تیکت",
        description="پاسخ به تیکت توسط پشتیبان",
        request=TicketResponseSerializer,
        examples=[
            OpenApiExample(
                'درخواست نمونه',
                value={'response': 'مشکل شما بررسی و حل شد'},
                request_only=True
            )
        ]
    )
    @action(detail=True, methods=['post'], permission_classes=[CanRespondToTicket])
    def respond(self, request, pk=None):
        ticket = self.get_object()
        
        serializer = TicketResponseSerializer(
            data=request.data,
            context={'ticket': ticket}
        )
        serializer.is_valid(raise_exception=True)
        
        ticket.response = serializer.validated_data['response']
        ticket.responder = request.user
        ticket.status = Ticket.STATUS_IN_PROGRESS
        ticket.save()
        
        return Response(TicketSerializer(ticket).data)
    
    @extend_schema(summary="بستن تیکت", description="بستن تیکت توسط پشتیبان")
    @action(detail=True, methods=['post'], permission_classes=[CanRespondToTicket])
    def close(self, request, pk=None):
        ticket = self.get_object()
        ticket.status = Ticket.STATUS_CLOSED
        ticket.save()
        return Response({'detail': 'تیکت بسته شد'})


class ContractorScheduleViewSet(viewsets.ModelViewSet):
    queryset = ContractorSchedule.objects.all()
    serializer_class = ContractorScheduleSerializer
    permission_classes = [IsAuthenticated, IsContractor]
    
    def get_queryset(self):
        return ContractorSchedule.objects.filter(contractor=self.request.user)
    
    @extend_schema(
        summary="برنامه کاری پیمانکار",
        description="لیست برنامه‌های کاری پیمانکار"
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @extend_schema(
        summary="افزودن برنامه کاری",
        description="افزودن برنامه کاری جدید با زمان و مکان",
        examples=[
            OpenApiExample(
                'درخواست نمونه',
                value={
                    'advertisement': 1,
                    'start_time': '2024-01-15T09:00:00Z',
                    'end_time': '2024-01-15T12:00:00Z',
                    'location': 'تهران، میدان ولیعصر'
                },
                request_only=True
            )
        ]
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)
    
    @extend_schema(
        summary="برنامه روزانه",
        description="دریافت برنامه کاری یک روز خاص",
        parameters=[
            OpenApiParameter(
                name='date',
                type=OpenApiTypes.DATE,
                description='تاریخ مورد نظر (YYYY-MM-DD)'
            )
        ]
    )
    @action(detail=False, methods=['get'])
    def daily(self, request):
        date_str = request.query_params.get('date')
        if not date_str:
            return Response({'detail': 'پارامتر date الزامی است'}, status=status.HTTP_400_BAD_REQUEST)
        
        from datetime import datetime
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return Response({'detail': 'فرمت تاریخ نامعتبر'}, status=status.HTTP_400_BAD_REQUEST)
        
        schedules = self.get_queryset().filter(
            start_time__date=date
        ).order_by('start_time')
        
        serializer = self.get_serializer(schedules, many=True)
        return Response(serializer.data)


class UserListView(generics.ListAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsSupportOrAdmin]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['role']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    
    @extend_schema(
        summary="لیست کاربران",
        description="لیست همه کاربران (فقط برای پشتیبان و مدیر)"
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)
