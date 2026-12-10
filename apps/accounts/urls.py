from django.urls import path

from . import management_views, views


urlpatterns = [

    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("manage/users/", management_views.user_management, name="user_management"),
    path("manage/users/<int:pk>/groups/", management_views.manage_user_groups, name="manage_user_groups"),
    path("watchlist/", views.watchlist, name="watchlist"),
    path("profile/", views.my_profile, name="my_profile"),
    path("profile/edit/", views.edit_profile, name="edit_profile"),
    path("profile/<str:username>/", views.user_profile, name="user_profile"),

]