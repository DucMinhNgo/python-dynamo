import os
import boto3
from botocore.exceptions import ClientError
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()  # optional - if you use .env file

# Configuration
DYNAMODB_ENDPOINT = os.getenv("DYNAMODB_ENDPOINT", "http://localhost:8000")
AWS_REGION        = os.getenv("AWS_DEFAULT_REGION", "ap-southeast-1")

dynamodb = boto3.resource(
    "dynamodb",
    endpoint_url=DYNAMODB_ENDPOINT,
    region_name=AWS_REGION,
    aws_access_key_id="dummy",
    aws_secret_access_key="dummy",
)

TABLE_NAME = "Users"
TABLE = dynamodb.Table(TABLE_NAME)


def create_table_if_not_exists():
    """Create table if it doesn't exist (useful for local dev)"""
    try:
        TABLE.load()
        print(f"Table '{TABLE_NAME}' already exists.")
    except ClientError as e:
        if e.response["Error"]["Code"] == "ResourceNotFoundException":
            print(f"Creating table '{TABLE_NAME}' ...")
            dynamodb.create_table(
                TableName=TABLE_NAME,
                KeySchema=[
                    {"AttributeName": "user_id", "KeyType": "HASH"},
                ],
                AttributeDefinitions=[
                    {"AttributeName": "user_id", "AttributeType": "S"},
                ],
                BillingMode="PAY_PER_REQUEST",
            )
            TABLE.wait_until_exists()
            print("Table created successfully.")
        else:
            raise


# CRUD Operations

def create_user(user_id: str, name: str, email: str, age: int = None):
    item = {
        "user_id": user_id,
        "name": name,
        "email": email,
        "age": age,
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }
    try:
        TABLE.put_item(Item=item)
        print(f"Created user: {user_id}")
        return item
    except ClientError as e:
        print(f"Error creating user: {e}")
        return None


def read_user(user_id: str):
    try:
        response = TABLE.get_item(Key={"user_id": user_id})
        return response.get("Item")
    except ClientError as e:
        print(f"Error reading user: {e}")
        return None


def update_user(user_id: str, name: str = None, age: int = None):
    update_expression = []
    expression_attribute_values = {}
    expression_attribute_names = {}

    if name is not None:
        update_expression.append("#n = :name")
        expression_attribute_names["#n"] = "name"
        expression_attribute_values[":name"] = name

    if age is not None:
        update_expression.append("age = :age")
        expression_attribute_values[":age"] = age

    if not update_expression:
        print("Nothing to update")
        return None

    update_expression.append("updated_at = :updated")
    expression_attribute_values[":updated"] = datetime.utcnow().isoformat()

    try:
        response = TABLE.update_item(
            Key={"user_id": user_id},
            UpdateExpression="SET " + ", ".join(update_expression),
            ExpressionAttributeValues=expression_attribute_values,
            ExpressionAttributeNames=expression_attribute_names if expression_attribute_names else None,
            ReturnValues="ALL_NEW",
        )
        print(f"Updated user: {user_id}")
        return response.get("Attributes")
    except ClientError as e:
        print(f"Error updating user: {e}")
        return None


def delete_user(user_id: str):
    try:
        TABLE.delete_item(Key={"user_id": user_id})
        print(f"Deleted user: {user_id}")
        return True
    except ClientError as e:
        print(f"Error deleting user: {e}")
        return False


def list_all_users():
    try:
        response = TABLE.scan()
        return response.get("Items", [])
    except ClientError as e:
        print(f"Error listing users: {e}")
        return []


# Demo

if __name__ == "__main__":
    print("=== DynamoDB Local CRUD Demo ===\n")

    create_table_if_not_exists()

    # Create
    create_user("u001", "Nguyễn Văn A", "a@example.vn", 28)
    create_user("u002", "Trần Thị B", "b@example.vn", 34)

    # Read
    print("\nReading user u001:")
    print(read_user("u001"))

    # Update
    print("\nUpdating user u001 age → 29")
    update_user("u001", age=29)

    print("After update:")
    print(read_user("u001"))

    # List
    print("\nAll users:")
    for user in list_all_users():
        print(user)

    # Delete
    print("\nDeleting u002...")
    delete_user("u002")

    print("\nFinal list:")
    for user in list_all_users():
        print(user)