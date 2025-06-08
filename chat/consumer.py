# import json
# from channels.generic.websocket import AsyncWebsocketConsumer
# from django.utils.timezone import localtime
# from channels.db import database_sync_to_async
# from .models import Message
# from django.contrib.auth.models import User


# class ChatConsumer(AsyncWebsocketConsumer):

#     async def connect(self):
#         self.roomGroupName = "group_chat_gfg"
#         await self.channel_layer.group_add(
#             self.roomGroupName,
#             self.channel_name
#         )
#         await self.accept()

#         # Send last 50 messages to the connecting user
#         messages = await self.get_last_50_messages()
#         for msg in messages:
#             # Get username using sync_to_async
#             username = await self.get_message_username(msg)
#             await self.send(text_data=json.dumps({
#                 'username': username,
#                 'message': msg.content,
#                 'timestamp': localtime(msg.timestamp).strftime("%H:%M"),
#             }))

#     async def disconnect(self, close_code):
#         await self.channel_layer.group_discard(
#             self.roomGroupName,
#             self.channel_name
#         )

#     async def receive(self, text_data):
#         data = json.loads(text_data)
#         print("Received from client:", data) 
#         username = data['username']
#         message = data['message']

#         user = await self.get_user_by_username(username)
#         if user is None:
#             print(f"User {username} not found!")
#             return
            
#         msg = await self.create_message(user, message)

#         await self.channel_layer.group_send(
#             self.roomGroupName,
#             {
#                 'type': 'sendMessage',
#                 'username': user.username,
#                 'message': msg.content,
#                 'timestamp': localtime(msg.timestamp).strftime("%H:%M"),
#             }
#         )

#     async def sendMessage(self, event):
#         await self.send(text_data=json.dumps({
#             'username': event['username'],
#             'message': event['message'],
#             'timestamp': event['timestamp'],
#         }))

#     # -------------- SYNC WRAPPERS BELOW -----------------

#     @database_sync_to_async
#     def get_last_50_messages(self):
#         return list(Message.objects.select_related('user').order_by('-timestamp')[:50][::-1])

#     @database_sync_to_async
#     def get_message_username(self, msg):
#         return msg.user.username

#     @database_sync_to_async
#     def get_user_by_username(self, username):
#         try:
#             return User.objects.get(username=username)
#         except User.DoesNotExist:
#             return None

#     @database_sync_to_async
#     def create_message(self, user, content):
#         return Message.objects.create(user=user, content=content)





import json
from channels.generic.websocket import AsyncWebsocketConsumer
from django.utils.timezone import localtime, now
from channels.db import database_sync_to_async
from .models import Message, Chat
from django.contrib.auth.models import User
import datetime

class ChatConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        self.chat_id = self.scope['url_route']['kwargs']['chat_id']
        self.room_group_name = f'chat_{self.chat_id}'
        
        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()

    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        data = json.loads(text_data)
        message = data['message']
        user = self.scope['user']
        
        if not user.is_authenticated:
            return
        
        # Create message in this specific chat
        msg = await self.create_message(self.chat_id, user, message)
        
        if msg is None:
            return
            
        # Update chat's updated_at timestamp
        await self.update_chat_timestamp(self.chat_id)

        # Send message to room group (this will handle broadcasting to all clients)
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'message': msg.content,
                'username': user.username,
                'timestamp': msg.timestamp.strftime("%H:%M"),
                'user_id': user.id
            }
        )

    async def chat_message(self, event):
        # Send message to WebSocket
        await self.send(text_data=json.dumps({
            'username': event['username'],
            'message': event['message'],
            'timestamp': event['timestamp'],
            'is_own_message': event['user_id'] == self.scope['user'].id
        }))

    # Database sync wrappers
    @database_sync_to_async
    def get_last_50_messages(self, chat_id):
        try:
            chat = Chat.objects.get(id=chat_id)
            return list(chat.messages.select_related('user').order_by('-timestamp')[:50][::-1])
        except Chat.DoesNotExist:
            return []

    @database_sync_to_async
    def get_message_username(self, msg):
        return msg.user.username

    @database_sync_to_async
    def create_message(self, chat_id, user, content):
        try:
            chat = Chat.objects.get(id=chat_id)
            # Verify user is participant in this chat
            if user in chat.participants.all():
                return Message.objects.create(chat=chat, user=user, content=content)
        except Chat.DoesNotExist:
            pass
        return None
    
    @database_sync_to_async
    def update_chat_timestamp(self, chat_id):
        try:
            chat = Chat.objects.get(id=chat_id)
            chat.updated_at = now()
            chat.save()
        except Chat.DoesNotExist:
            pass