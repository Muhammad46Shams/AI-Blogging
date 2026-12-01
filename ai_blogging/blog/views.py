import json
import os
import re

import requests
from openai import APIConnectionError, OpenAI, OpenAIError
from youtube_transcript_api import (
    NoTranscriptFound,
    TranscriptsDisabled,
    YouTubeTranscriptApi,
    YouTubeTranscriptApiException,
)

from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required

from .models import BlogPost

@login_required
def index(request):
    return render(request, 'frontend/index.html')


def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect('index')

        return render(request, 'frontend/login.html', {
            'error_message': 'Invalid username or password.',
            'username': username,
        })

    return render(request, 'frontend/login.html')
    
def user_signup(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        repeat_password = request.POST.get('repeat_password', '')

        error_message = None
        if password != repeat_password:
            error_message = 'Passwords do not match.'
        elif User.objects.filter(username=username).exists():
            error_message = 'That username is already taken.'
        elif User.objects.filter(email=email).exists():
            error_message = 'An account with that email already exists.'
        else:
            try:
                validate_password(password)
            except ValidationError as e:
                error_message = ' '.join(e.messages)

        if error_message:
            return render(request, 'frontend/signup.html', {
                'error_message': error_message,
                'username': username,
                'email': email,
            })

        user = User.objects.create_user(username=username, email=email, password=password)
        login(request, user)
        return redirect('index')

    return render(request, 'frontend/signup.html')

def user_logout(request):
    logout(request)
    return redirect('index')


@login_required
def all_blogs(request):
    posts = BlogPost.objects.filter(user = request.user).order_by('-created_at')
    print(posts)
    return render(request, 'frontend/all-blogs.html', {'posts': posts})


@login_required
def blog_details(request, post_id):
    # Only find the post if it belongs to the logged-in user
    blog_post = BlogPost.objects.filter(id=post_id, user=request.user).first()
    if blog_post is None:
        raise Http404('Blog post not found.')
    return render(request, 'frontend/blog-details.html', {'post': blog_post})   

YOUTUBE_LINK_PATTERN = re.compile(
    r'^(https?://)?(www\.|m\.)?(youtube\.com/(watch\?v=|shorts/|embed/)|youtu\.be/)(?P<video_id>[\w-]{11})'
)


def get_youtube_title(youtube_link):
    """Get the video's title from YouTube's public oEmbed endpoint (no API key needed)."""
    response = requests.get(
        'https://www.youtube.com/oembed',
        params={'url': youtube_link, 'format': 'json'},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()['title']


def get_transcript(video_id):
    """Download the video's captions and join them into one block of text.

    Prefers English captions; otherwise uses whatever language is available.
    """
    api = YouTubeTranscriptApi()
    transcript_list = api.list(video_id)
    try:
        transcript = transcript_list.find_transcript(['en', 'en-US', 'en-GB'])
    except NoTranscriptFound:
        transcript = next(iter(transcript_list))

    snippets = transcript.fetch()
    text = ' '.join(snippet.text for snippet in snippets)

    # Remove the ">>" markers YouTube captions use to show a change of speaker,
    # then collapse the leftover extra spaces and line breaks into single spaces
    text = text.replace('>>', ' ')
    return ' '.join(text.split())


def generate_blog_with_ai(title, transcript):
    """Send the video title and transcript to the local Ollama model and get back a blog post.

    Ollama runs on this computer and offers an OpenAI-compatible API, so the openai
    package is used to talk to it. No API key is needed; "ollama" is just a placeholder.
    """
    client = OpenAI(
        base_url=os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434/v1'),
        api_key='ollama',
        timeout=600,
    )
    response = client.chat.completions.create(
        model=os.getenv('OLLAMA_MODEL', 'qwen3.5:4b'),
        messages=[
            {
                'role': 'system',
                'content': (
                    'You are a skilled blog writer. Using the YouTube video transcript provided, '
                    'write a well-structured, engaging blog post in English. Include an introduction, '
                    'several sections with short headings, and a conclusion. Do not mention that it '
                    'came from a video or a transcript. Write plain text only (no Markdown symbols '
                    'like # or **), and separate paragraphs and headings with a blank line.'
                ),
            },
            {'role': 'user', 'content': f'Video title: {title}\n\nTranscript:\n{transcript}'},
        ],
    )
    content = response.choices[0].message.content or ''
    # Some models include their reasoning in <think>...</think> tags; remove it
    content = re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL)
    return content.strip()


def generate_blog(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST requests are allowed.'}, status=405)

    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Please log in to generate a blog.'}, status=401)

    try:
        data = json.loads(request.body)
        youtube_link = data['link'].strip()
    except (json.JSONDecodeError, KeyError, AttributeError):
        return JsonResponse({'error': 'Invalid data sent.'}, status=400)

    if not youtube_link:
        return JsonResponse({'error': 'Please enter a YouTube link.'}, status=400)

    match = YOUTUBE_LINK_PATTERN.match(youtube_link)
    if not match:
        return JsonResponse({'error': 'That does not look like a valid YouTube link.'}, status=400)
    video_id = match.group('video_id')

    # 1. Get the video title
    try:
        title = get_youtube_title(youtube_link)
    except requests.RequestException:
        return JsonResponse({'error': 'Could not find that YouTube video. Check the link.'}, status=400)

    # 2. Get the transcript
    try:
        transcript = get_transcript(video_id)
    except (TranscriptsDisabled, NoTranscriptFound, StopIteration):
        return JsonResponse({'error': 'This video has no captions, so a transcript could not be found.'}, status=400)
    except YouTubeTranscriptApiException:
        return JsonResponse({'error': 'Could not get the transcript from YouTube. Please try again later.'}, status=502)

    # 3. Generate the blog with AI (local Ollama model)
    try:
        blog_content = generate_blog_with_ai(title, transcript)
    except APIConnectionError:
        return JsonResponse({'error': 'Could not connect to Ollama. Make sure the Ollama app is running.'}, status=502)
    except OpenAIError as e:
        return JsonResponse({'error': f'The AI could not generate the blog: {e}'}, status=502)

    if not blog_content:
        return JsonResponse({'error': 'The AI returned an empty blog. Please try again.'}, status=502)

    # 4. Save the blog post for the logged-in user
    blog_post = BlogPost.objects.create(
        user=request.user,
        youtube_title=title,
        youtube_link=youtube_link,
        generated_content=blog_content,
    )

    return JsonResponse({'id': blog_post.id, 'title': title, 'content': blog_content})
