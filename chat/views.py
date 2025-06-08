from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import logout
from django.contrib.auth.models import User
from django.db.models import Q, Max
from django.http import JsonResponse
from chat.models import Message, Chat
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login


@login_required
def chatPage(request, chat_id=None):
    user = request.user
    
    # Get all chats for this user, ordered by last message
    user_chats = Chat.objects.filter(participants=user).annotate(
        last_message_time=Max('messages__timestamp')
    ).order_by('-last_message_time', '-updated_at')
    
    # Prepare chat list with last message info
    chat_list = []
    for chat in user_chats:
        last_message = chat.get_last_message()
        chat_info = {
            'chat': chat,
            'display_name': chat.get_display_name(user),
            'last_message': last_message.content if last_message else "No messages yet",
            'last_message_time': last_message.timestamp if last_message else chat.created_at,
            'unread_count': chat.messages.filter(is_read=False).exclude(user=user).count()
        }
        chat_list.append(chat_info)
    
    # Get current chat and messages
    current_chat = None
    messages = []
    if chat_id:
        current_chat = get_object_or_404(Chat, id=chat_id, participants=user)
        messages = current_chat.messages.all().order_by('timestamp')
        # Mark messages as read
        current_chat.messages.filter(is_read=False).exclude(user=user).update(is_read=True)
    
    context = {
        'chat_list': chat_list,
        'current_chat': current_chat,
        'messages': messages,
        'current_user': user,
    }
    return render(request, "chat/chatPage.html", context)

def signup_user(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  # Automatically log in the user after signup
            return redirect('chat-page')  # Redirect to chat page
    else:
        form = UserCreationForm()
    
    return render(request, 'chat/SignupPage.html', {'form': form})


@login_required
def search_users(request):
    query = request.GET.get('q', '').strip()
    if len(query) < 2:
        return JsonResponse({'users': []})
    
    # Search for users (excluding current user)
    users = User.objects.filter(
        username__icontains=query
    ).exclude(id=request.user.id)[:10]
    
    user_list = []
    for user in users:
        # Check if there's already a private chat between these users
        existing_chat = Chat.objects.filter(
            chat_type='private',
            participants=request.user
        ).filter(participants=user).first()
        
        user_list.append({
            'id': user.id,
            'username': user.username,
            'existing_chat_id': existing_chat.id if existing_chat else None
        })
    
    return JsonResponse({'users': user_list})

@login_required
def start_chat(request, user_id):
    other_user = get_object_or_404(User, id=user_id)
    
    # Check if chat already exists
    existing_chat = Chat.objects.filter(
        chat_type='private',
        participants=request.user
    ).filter(participants=other_user).first()
    
    if existing_chat:
        return redirect('chat-page-with-id', chat_id=existing_chat.id)
    
    # Create new private chat
    chat = Chat.objects.create(chat_type='private')
    chat.participants.add(request.user, other_user)
    
    return redirect('chat-page-with-id', chat_id=chat.id)

def logout_user(request):
    logout(request)
    return render(request, 'chat/logout.html')