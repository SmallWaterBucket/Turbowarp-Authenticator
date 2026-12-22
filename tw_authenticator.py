import scratchattach as sa
import threading ,time
from datetime import datetime, timedelta, timezone
from time import strftime
from random import randint
from dataclasses import dataclass
from functools import wraps
import MySQLdb
import hashlib

cloud = sa.get_tw_cloud("1453236345") # main project that sends all the requests
client = cloud.requests()
verification_hashes = {}
project = sa.get_project("1366081158") # project to post verification codes in
password_path = "/home/ubuntu/password.txt" # path to the password for the db

# IMPORTANT:
# This project stores the comment ids used for authentication so they can't be reused
# here I use mysql for this storage.
# If you want to use it without MySQL then replace the functions:
# def add_comment_id(comment_id):
# and
# def comment_used(comment_id):
# with alternatives that do the same



@client.request
def ping(): #called when client receives request
    return "pong" #sends back 'pong' to the Scratch project

@client.request
def authenticate(username, prev_hash):        
    comments = project.comments(limit=100)
    comment = ""
    for loop_comment in comments: # finds the latest comment from a user
        if loop_comment.author_name.lower() == username.lower():
            comment = loop_comment
            break
    if comment:
        comment_id = int(comment.id)

        if comment_used(comment_id):
            print(f"[{get_time()}] User \"{username}\" tried bypassing  security measures in function \"authenticate\".")
            return "Good try, but this is already fixed."

        comment = comment.content

        hash_of_prev_hash = sha_256(prev_hash)

        print(f"prev_hash: {prev_hash}")
        print(f"hash_of_prev_hash: {hash_of_prev_hash}")
        print(f"comment: {comment}")
        
        if str(hash_of_prev_hash) == str(comment): # checks the hash
            if not add_comment_id(comment_id):
                print(f"[{get_time()}] Error in add_comment_id")
                return "Error|Something went wrong, please contact me in the comments."
            
            verification_hashes[username] = str(prev_hash)

            print(f"[{get_time()}] Authenticated user {username}")
            return "Authenticated"
        
    print(f"[{get_time()}] Failed to authenticate user {username}")
    return "Failed"

def add_comment_id(comment_id):
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute("INSERT INTO authentication_comments (id) VALUES (%s)", (comment_id,))
        db.commit()
    except MySQLdb.IntegrityError:
        return False
    return comment_used(comment_id)
def comment_used(comment_id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT id FROM authentication_comments WHERE id = %s", (comment_id,))
    res = cursor.fetchone()
    if not res:
        return False
    return True

def verified_request(func):
    @wraps(func)
    def wrapper(username, prev_hash, *args, **kwargs):
        function_name = func.__name__
        status = verify_user(username, prev_hash,function_name)
        if status != "Verified":
            return status
        return func(username, *args, **kwargs)
    return wrapper
    
def verify_user(username,prev_hash, function_name):
    
    verificator = verification_hashes.get(username)

    if not verificator:
        print(f"User \"{username}\" tried executing \"{function_name}\" without authentication")
        return "Not authenticated"        

    hash_of_prev_hash = sha_256(prev_hash)

    print(f"prev_hash: {prev_hash}")
    print(f"hash_of_prev_hash: {hash_of_prev_hash}")
    print(f"verificator: {verificator}")
    
    if str(hash_of_prev_hash) == str(verificator):

        verification_hashes[username] = str(prev_hash)
        print(f"[{get_time()}] Verified user \"{username}\" for function: \"{function_name}\"")
        return "Verified"
    else:
        print(f"[{get_time()}] Failed to verify user: \"{username}\" for function: \"{function_name}\"")
        return "Failed"


def get_db():
    password = open(password_path,"r").read().strip()
    db = MySQLdb.connect(
        host="localhost",
        user="scratch",
        passwd=password,
        database="scratch"
    )
    return db

def sha_256(input):
    return hashlib.sha256(input.encode("utf-8")).hexdigest()


def get_time():
    return str(datetime.now().strftime("%B %d, %Y  %H:%M:%S"))



# Your requests
@client.request
@verified_request # include this if you want to check for the legitimacy of the sender of the request
def test(username, text):  # very simple example for how to use the verified requests
    return f"{str(username)} : {str(text)}"






@client.event
def on_ready():
    print("Request handler is running")

client.start(thread=False) # thread=True is an optional argument. It makes the cloud requests handler run in a thread
