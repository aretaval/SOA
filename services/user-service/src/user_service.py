from flask import Flask, request, jsonify, make_response
from sqlalchemy.dialects.postgresql import UUID
import uuid
import secrets
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from os import environ
# from . import post_service_grpc_client
from post_service_grpc_client import PostServiceClient
import post_service_pb2
import post_service_pb2_grpc


app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = environ.get('DB_URL')
db = SQLAlchemy(app)

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    login = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    first_name = db.Column(db.String(80))
    last_name = db.Column(db.String(80))
    birth_date = db.Column(db.Date)
    email = db.Column(db.String(120), unique=True)
    phone_number = db.Column(db.String(16), index=True)
    auth_token = db.Column(db.String(128), unique=True)    

    def json(self):
        return {'login': self.login,
                 'first name': self.first_name, 'last name': self.last_name, 
                 'email': self.email, 'phone number': self.phone_number}
    

def check_credentials(login, password):
    # checking if there is a user with this login and the password is correct
    user = User.query.filter_by(login=login).first()

    if user is None:
        return False
    
    return check_password_hash(user.password_hash, password)

def check_login(login):
    # checking if this login is available
    user = User.query.filter_by(login=login).first()
    return user is None

def hash_password(password):
    return generate_password_hash(password)

def generate_token():
    return secrets.token_urlsafe(32)

def get_user_from_token(auth_token):
    if not auth_token:
        return None
    return User.query.filter_by(auth_token=auth_token).first()

# ===== USER ENDPOINTS =====

@app.route('/test', methods=['GET'])
def test():
    return make_response(jsonify({'message': 'test_route'}), 200)

@app.route('/user/signup', methods=['POST'])
def create_user():
    try:
        data = request.get_json()

        if not "login" in data:
            return make_response(jsonify({'message': 'no login'}), 401)
        
        login = data['login']

        if not "password" in data:
            return make_response(jsonify({'message': 'no password'}), 401)
        
        password = data['password']
            
        
        if not check_login(login):
            return make_response(jsonify({'message': 'the login is already in use'}), 401)        

        new_user = User(login=login, password_hash=hash_password(password))
        db.session.add(new_user)
        db.session.commit()
        return make_response(jsonify({'message': 'user_created'}), 201)
    except Exception as e:
        return make_response(jsonify({'message': 'error creating user'}), 500)

@app.route('/user/signin', methods=['POST'])
def authorise_user():
    try:
        data = request.get_json()
        login = data['login']
        password = data['password']

        if not check_credentials(login=login, password=password):
            return make_response(jsonify({'message': 'wrong login or password'}), 401)

        user = User.query.filter_by(login=login).first()
        if not user.auth_token:
            user.auth_token = generate_token()
            db.session.commit()
                       
        return make_response(jsonify({'message': f'welcome back, {user.login}', 'auth token': user.auth_token}), 200)
               
    except Exception as e:
        return make_response(jsonify({'message': 'error signing in'}), 500)

@app.route('/users', methods=['GET'])
def get_users():
    try:
        users = User.query.all()
        return make_response(jsonify({'users': [user.json() for user in users]}), 200)
    except Exception as e:
        return make_response(jsonify({'message': 'error getting users'}), 500)    

@app.route('/user/update', methods=['PUT'])
def update_user():
    auth_token = request.headers.get('Authorization')

    if not auth_token:
        return make_response(jsonify({'message': 'no "Authorization" header'}), 401)
    
    try:
        user = User.query.filter_by(auth_token=auth_token).first()
        if user is None:
            return make_response(jsonify({'message': 'authorization token not valid'}), 401)

        data = request.get_json()

        if "first_name" in data:
            user.first_name = data.get("first_name")

        if "last_name" in data:
            user.last_name = data.get("last_name")

        if "birth_date" in data:
            user.birth_date = data.get('birth_date')

        if "email" in data:
            user.email = data.get('email')

        if "phone_number" in data:
            user.phone_number = data.get("phone_number")

        db.session.commit()
        return make_response(jsonify({'message': f'user {user.login} information updated'}), 200)
            
    except Exception as e:
        return make_response(jsonify({'message': 'error updating user'}), 500)        

# ===== POST ENDPOINTS =====

@app.route('/posts', methods=['POST'])
def create_post():
    auth_token = request.headers.get('Authorization')
    user = get_user_from_token(auth_token)
    
    if not user:
        return make_response(jsonify({'message': 'no "Authorization" header'}), 401)
    
    try:
        data = request.get_json()
        title = data.get('title')
        content = data.get('content')
        
        if not title or not content:
            return make_response(jsonify({'message': 'Title and content are required'}), 400)
        
        # Create post via gRPC
        post_client = PostServiceClient()
        response = post_client.create_post(
            author_id=str(user.id),
            title=title,
            content=content
        )
        
        return make_response(jsonify({
            'message': 'Post created successfully',
            'post_id': response.post_id
        }), 201)
        
    except Exception as e:
        return make_response(jsonify({'message': 'Error creating post'}), 500)

@app.route('/posts/<post_id>', methods=['GET'])
def get_post_by_id(post_id):
    """Get a specific post by ID"""
    auth_token = request.headers.get('Authorization')
    user = get_user_from_token(auth_token)
    
    if not user:
        return make_response(jsonify({'message': 'Authorization required'}), 401)
    
    try:
        # Get post via gRPC
        post_client = PostServiceClient()
        response = post_client.get_post(
            post_id=post_id,
            requester_id=str(user.id)
        )
        if response.state == post_service_pb2.StateEnum.OK:
            return make_response(jsonify({
                'post': {
                'post_id': post_id,
                'author_id': response.post.author_id,
                'title': response.post.post_title,
                'content': response.post.post_content
            }}), 200)

        elif response.state == post_service_pb2.StateEnum.POST_NOT_FOUND:
            return make_response(jsonify({'message': 'Post not found'}), 404)
        elif response.state == post_service_pb2.StateEnum.ACCESS_DENIED:
            return make_response(jsonify({'message': 'Access denied'}), 403)
        elif response.state == post_service_pb2.StateEnum.SERVER_ERROR:
            return make_response(jsonify({'message': 'Post server error'}), 500)
        
        return make_response(jsonify({'message': 'Unknown error'}), 500) 
        
    except Exception as e:
        return make_response(jsonify({'message': 'User server error'}), 500)

@app.route('/posts/<post_id>', methods=['PUT'])
def update_post(post_id):
    """Update a post"""
    auth_token = request.headers.get('Authorization')
    user = get_user_from_token(auth_token)
    
    if not user:
        return make_response(jsonify({'message': 'Authorization required'}), 401)
    
    try:
        data = request.get_json()
        title = data.get('title')
        content = data.get('content')
        
        if not title or not content:
            return make_response(jsonify({'message': 'Title and content are required'}), 400)
        
        # Update post via gRPC
        post_client = PostServiceClient()
        response = post_client.update_post(
            post_id=post_id,
            author_id=str(user.id),
            title=title,
            content=content
        )
        if response.state == post_service_pb2.StateEnum.OK:
            return make_response(jsonify({'message': 'Post updated successfully'}), 200)        
        elif response.state == post_service_pb2.StateEnum.POST_NOT_FOUND:
            return make_response(jsonify({'message': 'Post not found'}), 404)
        elif response.state == post_service_pb2.StateEnum.ACCESS_DENIED:
            return make_response(jsonify({'message': 'Access denied'}), 403)
        elif response.state == post_service_pb2.StateEnum.SERVER_ERROR:
            return make_response(jsonify({'message': 'Post server error'}), 500)
        
        return make_response(jsonify({'message': 'Unknown error'}), 500) 
    except Exception as e:
        return make_response(jsonify({'message': 'User server error'}), 500)

@app.route('/posts/<post_id>', methods=['DELETE'])
def delete_post(post_id):
    """Delete a post"""
    auth_token = request.headers.get('Authorization')
    user = get_user_from_token(auth_token)
    
    if not user:
        return make_response(jsonify({'message': 'Authorization required'}), 401)
    
    try:
        # Delete post via gRPC
        post_client = PostServiceClient()
        response = post_client.delete_post(
            post_id=post_id,
            requester_id=str(user.id)
        )

        if response.state == post_service_pb2.StateEnum.OK:
            return make_response(jsonify({'message': 'Post deleted successfully'}), 200)
        if response.state == post_service_pb2.StateEnum.POST_NOT_FOUND:
            return make_response(jsonify({'message': 'Post not found'}), 404)
        elif response.state == post_service_pb2.StateEnum.ACCESS_DENIED:
            return make_response(jsonify({'message': 'Access denied'}), 403)
        elif response.state == post_service_pb2.StateEnum.SERVER_ERROR:
            return make_response(jsonify({'message': 'Post erver error'}), 500)
        
        return make_response(jsonify({'message': 'Unknown error'}), 500) 
    except Exception as e:
        return make_response(jsonify({'message': 'User server error'}), 500)

@app.route('/posts', methods=['GET'])
def get_all_posts():

    auth_token = request.headers.get('Authorization')
    user = get_user_from_token(auth_token)
    
    if not user:
        return make_response(jsonify({'message': 'Authorization required'}), 401)
    
    try:
        page = request.args.get('page', 1, type=int)
        limit = request.args.get('limit', 10, type=int)
        
        # Get posts via gRPC
        post_client = PostServiceClient()
        response = post_client.get_all_posts(
            author_id=str(user.id),
            requester_id=str(user.id),
            page=page,
            limit=limit
        )
        
        if response.state == post_service_pb2.StateEnum.ACCESS_DENIED:
            return make_response(jsonify({'message': 'Access denied'}), 403)
        elif response.state == post_service_pb2.StateEnum.SERVER_ERROR:
            return make_response(jsonify({'message': 'Post server error'}), 500)
        elif response.state != post_service_pb2.StateEnum.OK:
            return make_response(jsonify({'message': 'Unknown error'}), 500)

        posts_data = []
        for post in response.posts:
            posts_data.append({
                'post_id': post.post_id,
                'author_id': post.author_id,
                'title': post.post_title,
                'content': post.post_content
            })
        
        return make_response(jsonify({
            'posts': posts_data,
            'pagination': {
                'total_posts': response.pagination.total_posts,
                'total_pages': response.pagination.total_pages,
                'current_page': response.pagination.current_page,
                'has_next': response.pagination.has_next,
                'has_prev': response.pagination.has_prev,
                'limit': response.pagination.limit
            }
        }), 200)
        
    except Exception as e:
        return make_response(jsonify({'message': 'Error fetching posts'}), 500)


def main():
    
    with app.app_context():
        try:
            db.create_all()
            print("Database tables created successfully")
        except Exception as e:
            print(f"Error creating database tables: {e}")
            # sys.exit(1)
    
    app.run(host='0.0.0.0', port=4000, debug=True)

if __name__ == "__main__":
    main()
