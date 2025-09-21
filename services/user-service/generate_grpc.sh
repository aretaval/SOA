#!/bin/bash
echo "Generating gRPC client code from post_service.proto..."
python3 -m grpc_tools.protoc -I../post-service/proto --python_out=./src --grpc_python_out=./src ../post-service/proto/post_service.proto

echo "Generation complete! Files saved to src/grpc_generated/"