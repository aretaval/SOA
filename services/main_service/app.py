from flask import Flask, request, jsonify, make_response
from sqlalchemy.dialects.postgresql import UUID
import uuid

from flask_sqlalchemy import SQLAlchemy
from os import environ

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = environ.get('DB_URL')
db = SQLAlchemy(app)

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # id = db.Column(db.Integer, primary_key=True)
    login = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(128), nullable=False)
    first_name = db.Column(db.String(80))
    last_name = db.Column(db.String(80), nullable=True)
    birth_date = db.Column(db.Date, nullable=True)
    email = db.Column(db.String(120), unique=True, nullable=True)
    phone_number = db.Column(db.String(16), index=True, nullable=True)

    def json(self):
        return {'id': self.id, 'login': self.login, 'password': self.password,
                 'first name': self.first_name, 'last name': self.last_name, 
                 'email': self.email, 'phone number': self.phone_number}
    
# db.drop_all()
db.create_all()

@app.route('/test', methods=['GET'])
def test():
    return make_response(jsonify({'message': 'test_route'}), 200)

@app.route('/drop', methods=['GET'])
def drop():
    try:
        User.__table__.drop()
        return make_response(jsonify({'message': 'table dropped'}), 200)
    except e:
        return make_response(jsonify({'message': 'error dropping table'}), 500)

# create user
@app.route('/register', methods=['POST'])
def create_user():
    try:
        data = request.get_json()
        new_user = User(login=data['login'], password=data['password'])
        db.session.add(new_user)
        db.session.commit()
        return make_response(jsonify({'message': 'user_created'}), 201)
    except e:
        return make_response(jsonify({'message': 'error creating user'}), 500)

# get all users  
@app.route('/users', methods=['GET'])
def get_users():
    try:
        users = User.query.all()
        return make_response(jsonify({'users': [user.json() for user in users]}), 200)
    except e:
        return make_response(jsonify({'message': 'error getting users'}), 500)    


# update a user
@app.route('/users/<int:id>', methods=['PUT'])
def update_user(id):
    try:
        user = User.query.filter_by(id=id).first()
        if user:
            data = request.get_json()
            user.username = data['username']
            user.email = data['email']
            db.session.commit()
            return make_response(jsonify({'message': 'user_updated'}), 200)
        else:
            return make_response(jsonify({'message': 'user not found'}), 404)
    except e:
        return make_response(jsonify({'message': 'error updating user'}), 500)
    
# delete a user
@app.route('/users/<int:id>', methods=['DELETE'])
def delete_user(id):
    try:
        user = User.query.filter_by(id=id).first()
        if user:
            db.session.delete(user)
            db.session.commit()
            return make_response(jsonify({'message': 'user_deleted'}), 200)
        else:
            return make_response(jsonify({'message': 'user not found'}), 404)
    except e:
        return make_response(jsonify({'message': 'error deleting user'}), 500)