import logging
import os
from concurrent import futures
import grpc

# from grpc_generated import post_service_pb2, post_service_pb2_grpc
import post_service_pb2
import post_service_pb2_grpc
from post_service import MongoDBPostService, State

logger = logging.getLogger(__name__)

class PostServiceServicer(post_service_pb2_grpc.PostServiceServicer):
    def __init__(self, mongo_service: MongoDBPostService):
        self.mongo_service = mongo_service
    
    def CreatePost(self, request, context):
        try:
            post = request.post
            post_id = self.mongo_service.create_post(
                author_id=post.author_id,
                post_title=post.post_title,
                post_content=post.post_content
            )
            
            return post_service_pb2.CreatePostResponse(post_id=post_id)
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f"Error creating post: {str(e)}")
            return post_service_pb2.CreatePostResponse()
    
    def UpdatePost(self, request, context):
        try:
            post = request.post
            state = self.mongo_service.update_post(
                post_id=request.post_id,
                author_id=post.author_id,
                post_title=post.post_title,
                post_content=post.post_content
            )
            
            if state == State.OK:
                return post_service_pb2.UpdatePostResponse(state=post_service_pb2.StateEnum.OK)
            elif state == State.POST_NOT_FOUND:
                return post_service_pb2.UpdatePostResponse(state=post_service_pb2.StateEnum.POST_NOT_FOUND)
            elif state == State.ACCESS_DENIED:
                return post_service_pb2.UpdatePostResponse(state=post_service_pb2.StateEnum.ACCESS_DENIED)
            elif state == State.SERVER_ERROR:
                return post_service_pb2.UpdatePostResponse(state=post_service_pb2.StateEnum.SERVER_ERROR)
            else:
                return post_service_pb2.UpdatePostResponse(state=post_service_pb2.StateEnum.SERVER_ERROR)
                    
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f"Error updating post: {str(e)}")
            return post_service_pb2.UpdatePostResponse(state=post_service_pb2.StateEnum.SERVER_ERROR)
    
    def DeletePost(self, request, context):
        try:
            state = self.mongo_service.delete_post(
                post_id=request.post_id,
                requester_id=request.requester_id
            )
            
            if state == State.OK:
                return post_service_pb2.DeletePostResponse(state=post_service_pb2.StateEnum.OK)
            elif state == State.POST_NOT_FOUND:
                return post_service_pb2.DeletePostResponse(state=post_service_pb2.StateEnum.POST_NOT_FOUND)
            elif state == State.ACCESS_DENIED:
                return post_service_pb2.DeletePostResponse(state=post_service_pb2.StateEnum.ACCESS_DENIED)
            elif state == State.SERVER_ERROR:
                return post_service_pb2.DeletePostResponse(state=post_service_pb2.StateEnum.SERVER_ERROR)
            else:
                return post_service_pb2.DeletePostResponse(state=post_service_pb2.StateEnum.SERVER_ERROR)
                    
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f"Error deleting post: {str(e)}")
            return post_service_pb2.DeletePostResponse(state=post_service_pb2.StateEnum.SERVER_ERROR)
    
    def GetPost(self, request, context):
        try:
            state = self.mongo_service.get_post(
                post_id=request.post_id,
                requester_id=request.requester_id
            )
            
            if state == State.POST_NOT_FOUND:
                return post_service_pb2.GetPostResponse(state=post_service_pb2.StateEnum.POST_NOT_FOUND)
            elif state == State.ACCESS_DENIED:
                return post_service_pb2.GetPostResponse(state=post_service_pb2.StateEnum.ACCESS_DENIED)
            elif state == State.SERVER_ERROR:
                return post_service_pb2.GetPostResponse(state=post_service_pb2.StateEnum.SERVER_ERROR)
            
            # Since get_post only returns state now, we need to fetch the post separately
            post = self.mongo_service.posts_collection.find_one({"_id": request.post_id})
            if not post:
                return post_service_pb2.GetPostResponse(state=post_service_pb2.StateEnum.POST_NOT_FOUND)
            
            post_proto = post_service_pb2.Post(
                post_id=post["_id"],
                author_id=post["author_id"],
                post_title=post["post_title"],
                post_content=post["post_content"]
            )
            
            return post_service_pb2.GetPostResponse(
                state=post_service_pb2.StateEnum.OK,
                post=post_proto
            )
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f"Error getting post: {str(e)}")
            return post_service_pb2.GetPostResponse(state=post_service_pb2.StateEnum.SERVER_ERROR)
    
    def GetAllPosts(self, request, context):
        try:
            # Get pagination parameters with defaults
            page = request.page if request.page > 0 else 1
            limit = request.limit if request.limit > 0 else 10
            
            # Use the pagination method
            posts, total_posts, current_page, total_pages, state = self.mongo_service.get_all_posts_by_author(
                author_id=request.author_id,
                requester_id=request.requester_id,
                page=page,
                limit=limit
            )
            
            if state == State.ACCESS_DENIED:
                return post_service_pb2.GetAllPostsResponse(state=post_service_pb2.StateEnum.ACCESS_DENIED)
            elif state == State.SERVER_ERROR:
                return post_service_pb2.GetAllPostsResponse(state=post_service_pb2.StateEnum.SERVER_ERROR)
            
            # Convert posts to protobuf format
            post_protos = []
            for post in posts:
                post_proto = post_service_pb2.Post(
                    post_id=post["_id"],
                    author_id=post["author_id"],
                    post_title=post["post_title"],
                    post_content=post["post_content"]
                )
                post_protos.append(post_proto)
            
            # Create pagination info
            pagination_info = post_service_pb2.PaginationInfo(
                total_posts=total_posts,
                total_pages=total_pages,
                current_page=current_page,
                has_next=current_page < total_pages,
                has_prev=current_page > 1,
                limit=limit
            )
            
            return post_service_pb2.GetAllPostsResponse(
                posts=post_protos,
                pagination=pagination_info,
                state=post_service_pb2.StateEnum.OK
            )
            
        except Exception as e:
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f"Error getting all posts: {str(e)}")
            return post_service_pb2.GetAllPostsResponse(state=post_service_pb2.StateEnum.SERVER_ERROR)

def serve():
    # Configure logging
    logging.basicConfig(level=logging.INFO)
    
    # Get MongoDB connection string from environment variable
    mongo_uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/post_service')
    logger.info(f"Connecting to MongoDB at: {mongo_uri}")
    
    mongo_service = MongoDBPostService(mongo_uri)
    
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    post_service_pb2_grpc.add_PostServiceServicer_to_server(
        PostServiceServicer(mongo_service), server
    )
    
    server.add_insecure_port('[::]:50051')
    logger.info("Starting Post Service server on port 50051...")
    server.start()
    
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        logger.info("Shutting down server...")
        mongo_service.close()
        server.stop(0)

if __name__ == '__main__':
    serve()
    