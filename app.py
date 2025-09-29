from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory
from werkzeug.utils import secure_filename
import markdown
import os
import json
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'simple-secret-key'
app.config['MAX_CONTENT_LENGTH'] = 200 * 1024 * 1024  # 200MB max file size

POSTS_FILE = 'posts.json'
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'mp4', 'avi', 'mov', 'webm', 'mkv', '3gp', 'flv', 'wmv', 'html'}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def load_posts():
    if os.path.exists(POSTS_FILE):
        with open(POSTS_FILE, 'r') as f:
            return json.load(f)
    return []

def save_posts(posts):
    with open(POSTS_FILE, 'w') as f:
        json.dump(posts, f, indent=2)



@app.route('/')
def index():
    posts = load_posts()
    return render_template('index.html', posts=posts)



@app.route('/post/<int:post_id>')
def view_post(post_id):
    posts = load_posts()
    if post_id < len(posts):
        post = posts[post_id]
        post['content_html'] = markdown.markdown(post['content'])
        return render_template('post.html', post=post, post_id=post_id)
    return redirect(url_for('index'))

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/static/uploads/<filename>')
def static_uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/new', methods=['GET', 'POST'])
def new_post():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        tags = [tag.strip() for tag in request.form['tags'].split(',') if tag.strip()]
        
        # Handle file uploads
        uploaded_files = []
        print(f"Files in request: {request.files}")
        if 'files' in request.files:
            files = request.files.getlist('files')
            print(f"Number of files: {len(files)}")
            for file in files:
                print(f"Processing file: {file.filename}")
                if file and file.filename != '':
                    file_ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else 'no_extension'
                    print(f"File extension: {file_ext}")
                    print(f"Is allowed: {allowed_file(file.filename)}")
                    print(f"File size: {len(file.read())} bytes")
                    file.seek(0)
                    
                    if allowed_file(file.filename):
                        try:
                            filename = secure_filename(file.filename)
                            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
                            filename = timestamp + filename
                            filepath = os.path.join(UPLOAD_FOLDER, filename)
                            print(f"Saving to: {filepath}")
                            file.save(filepath)
                            uploaded_files.append(filename)
                            print(f"File saved: {filename}")
                        except Exception as e:
                            print(f"Error saving file {file.filename}: {e}")
                            flash(f'Error uploading {file.filename}: {str(e)}', 'error')
                    else:
                        print(f"File {file.filename} not allowed - extension: {file_ext}")
                        flash(f'File type not allowed: {file.filename}', 'error')
                else:
                    print(f"Empty file or no filename: {file.filename}")
        print(f"Final uploaded_files: {uploaded_files}")
        
        posts = load_posts()
        new_post = {
            'title': title,
            'content': content,
            'tags': tags,
            'files': uploaded_files,
            'date': datetime.now().strftime('%Y-%m-%d %H:%M')
        }
        posts.insert(0, new_post)
        save_posts(posts)
        
        flash('Post created successfully!', 'success')
        return redirect(url_for('index'))
    
    return render_template('new_post.html')

@app.route('/search')
def search():
    query = request.args.get('q', '').lower()
    posts = load_posts()
    if query:
        filtered_posts = [post for post in posts if 
                         query in post['title'].lower() or 
                         query in post['content'].lower() or 
                         any(query in tag.lower() for tag in post.get('tags', []))]
    else:
        filtered_posts = posts
    return render_template('search.html', posts=filtered_posts, query=query)

@app.route('/tag/<tag_name>')
def posts_by_tag(tag_name):
    posts = load_posts()
    filtered_posts = [post for post in posts if tag_name in post.get('tags', [])]
    return render_template('tag_posts.html', posts=filtered_posts, tag=tag_name)

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)