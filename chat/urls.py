from django.urls import path, include
from chat import views as chat_views
from django.contrib.auth.views import LoginView, LogoutView


urlpatterns = [
    path("", chat_views.chatPage, name="chat-page"),

    # login-section
    path("auth/login/", LoginView.as_view(template_name="chat/LoginPage.html"), name="login-user"),
    path("auth/logout/", chat_views.logout_user, name="logout-user"),
    path("auth/signup/", chat_views.signup_user, name="signup-user"),

    path("", chat_views.chatPage, name="chat-page"),
    path("chat/<int:chat_id>/", chat_views.chatPage, name="chat-page-with-id"),
    path("search-users/", chat_views.search_users, name="search-users"),
    path("start-chat/<int:user_id>/", chat_views.start_chat, name="start-chat"),

    
]