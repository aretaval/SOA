import logging
import uuid
from typing import List, Optional, Dict, Any, Tuple
from pymongo import MongoClient
from enum import IntEnum

logger = logging.getLogger(__name__)

class State(IntEnum):
    OK = 0
    POST_NOT_FOUND = 1
    ACCESS_DENIED = 2
    SERVER_ERROR = 3

class MongoDBPostService:
    def __init__(self, connection_string: str, database_name: str = "post_service"):
        self.connection_string = connection_string
        self.database_name = database_name
        self.client = MongoClient(
            connection_string,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000
        )
        self.db = self.client[self.database_name]
        self.posts_collection = self.db["posts"]
        
        # Create indexes
        # self.posts_collection.create_index("_id", unique=True)
        # self.posts_collection.create_index("author_id")
        
        logger.info("Successfully connected to MongoDB")
    
    def create_post(self, author_id: str, post_title: str, post_content: str) -> str:
        post_id = str(uuid.uuid4())
        
        post_data = {
            "_id": post_id,
            "author_id": author_id,
            "post_title": post_title,
            "post_content": post_content
        }
        
        result = self.posts_collection.insert_one(post_data)
        return post_id
    
    def get_post(self, post_id: str, requester_id: str) -> State:
        try:
            post = self.posts_collection.find_one({"_id": post_id})
            
            if not post:
                return State.POST_NOT_FOUND
            
            if post.get("author_id") != requester_id:
                return State.ACCESS_DENIED
            
            return State.OK
            
        except Exception as e:
            logger.error(f"Error getting post: {e}")
            return State.SERVER_ERROR
    
    def update_post(self, post_id: str, author_id: str, post_title: str, post_content: str) -> State:
        try:
            post = self.posts_collection.find_one({"_id": post_id})
            
            if not post:
                return State.POST_NOT_FOUND
            
            if post.get("author_id") != author_id:
                return State.ACCESS_DENIED
            
            update_data = {
                "post_title": post_title,
                "post_content": post_content
            }
            
            result = self.posts_collection.update_one(
                {"_id": post_id},
                {"$set": update_data}
            )
            
            if result.modified_count > 0:
                return State.OK
            else:
                return State.POST_NOT_FOUND
                
        except Exception as e:
            logger.error(f"Error updating post: {e}")
            return State.SERVER_ERROR
    
    def delete_post(self, post_id: str, requester_id: str) -> State:
        try:
            post = self.posts_collection.find_one({"_id": post_id})
            
            if not post:
                return State.POST_NOT_FOUND
            
            if post.get("author_id") != requester_id:
                return State.ACCESS_DENIED
            
            result = self.posts_collection.delete_one({"_id": post_id})
            
            if result.deleted_count > 0:
                return State.OK
            else:
                return State.POST_NOT_FOUND
                
        except Exception as e:
            logger.error(f"Error deleting post: {e}")
            return State.SERVER_ERROR
    
    def get_all_posts_by_author(self, author_id: str, requester_id: str, 
                              page: int = 1, limit: int = 10) -> Tuple[List[Dict[str, Any]], int, int, int, State]:
        try:
            if author_id != requester_id:
                return [], 0, page, 0, State.ACCESS_DENIED
            
            skip = (page - 1) * limit
            total_posts = self.posts_collection.count_documents({"author_id": author_id})
            total_pages = (total_posts + limit - 1) // limit
            
            cursor = self.posts_collection.find({"author_id": author_id}) \
                .skip(skip) \
                .limit(limit)
            
            posts = []
            for post in cursor:
                posts.append(post)
            
            return posts, total_posts, page, total_pages, State.OK
            
        except Exception as e:
            logger.error(f"Error getting posts by author with pagination: {e}")
            return [], 0, page, 0, State.SERVER_ERROR
    
    def close(self):
        if self.client:
            self.client.close()
            