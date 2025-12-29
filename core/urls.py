from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    RegisterView, LoginView, LogoutView, ProfileView, UserRoleUpdateView,
    ContractorListView, ContractorProfileView, ContractorReviewsView,
    CustomerProfileView, CustomerAdvertisementsView,
    AdvertisementViewSet, ContractorRequestViewSet, ReviewViewSet,
    TicketViewSet, ContractorScheduleViewSet, UserListView
)

router = DefaultRouter()
router.register(r'advertisements', AdvertisementViewSet, basename='advertisement')
router.register(r'contractor-requests', ContractorRequestViewSet, basename='contractor-request')
router.register(r'reviews', ReviewViewSet, basename='review')
router.register(r'tickets', TicketViewSet, basename='ticket')
router.register(r'schedules', ContractorScheduleViewSet, basename='schedule')

urlpatterns = [
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/logout/', LogoutView.as_view(), name='logout'),
    
    path('profile/', ProfileView.as_view(), name='profile'),
    path('users/', UserListView.as_view(), name='user-list'),
    path('users/<int:user_id>/role/', UserRoleUpdateView.as_view(), name='user-role-update'),
    
    path('contractors/', ContractorListView.as_view(), name='contractor-list'),
    path('contractors/<int:pk>/', ContractorProfileView.as_view(), name='contractor-profile'),
    path('contractors/<int:pk>/reviews/', ContractorReviewsView.as_view(), name='contractor-reviews'),
    
    path('customers/<int:pk>/', CustomerProfileView.as_view(), name='customer-profile'),
    path('customers/<int:pk>/advertisements/', CustomerAdvertisementsView.as_view(), name='customer-advertisements'),
    
    path('', include(router.urls)),
]
