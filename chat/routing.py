from django.urls import path , include
from chat.consumer import ChatConsumer
from django.urls import re_path
from . import consumer

# Here, "" is routing to the URL ChatConsumer which 
# will handle the chat functionality.
websocket_urlpatterns = [
    # re_path(r'ws/chat/$', consumer.ChatConsumer.as_asgi()),
    re_path(r'ws/chat/(?P<chat_id>\d+)/$', consumer.ChatConsumer.as_asgi()),
]

