import grpc
import os
# from grpc_generated import post_service_pb2, post_service_pb2_grpc
import post_service_pb2
import post_service_pb2_grpc

class PostServiceClient:
    def __init__(self, host=None, port=None):
        self.host = host or os.getenv('POST_SERVICE_HOST', 'post-service')
        self.port = port or int(os.getenv('POST_SERVICE_PORT', '50051'))
# 
        # self.host = "post-service"
        # self.port = 50051

        self.channel = grpc.insecure_channel(f'{self.host}:{self.port}')
        self.stub = post_service_pb2_grpc.PostServiceStub(self.channel)
    
    def create_post(self, author_id, title, content):
        """Create a new post via gRPC"""
        post = post_service_pb2.Post(
            author_id=author_id,
            post_title=title,
            post_content=content
        )
        request = post_service_pb2.CreatePostRequest(post=post)
        return self.stub.CreatePost(request)
    
    def get_post(self, post_id, requester_id):
        """Get a specific post via gRPC"""
        request = post_service_pb2.GetPostRequest(
            post_id=post_id,
            requester_id=requester_id
        )
        return self.stub.GetPost(request)
    
    def update_post(self, post_id, author_id, title, content):
        """Update a post via gRPC"""
        post = post_service_pb2.Post(
            author_id=author_id,
            post_title=title,
            post_content=content
        )
        request = post_service_pb2.UpdatePostRequest(
            post_id=post_id,
            post=post
        )
        return self.stub.UpdatePost(request)
    
    def delete_post(self, post_id, requester_id):
        """Delete a post via gRPC"""
        request = post_service_pb2.DeletePostRequest(
            post_id=post_id,
            requester_id=requester_id
        )
        return self.stub.DeletePost(request)
    
    def get_all_posts(self, author_id, requester_id, page=1, limit=10):
        """Get all posts with pagination via gRPC"""
        request = post_service_pb2.GetAllPostsRequest(
            author_id=author_id,
            requester_id=requester_id,
            page=page,
            limit=limit
        )
        return self.stub.GetAllPosts(request)
    
    def close(self):
        """Close the gRPC channel"""
        self.channel.close()
