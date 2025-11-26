from flask import Flask, jsonify, request
from waitress import serve
import logging
import sys
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)

app = Flask(__name__)
logger = logging.getLogger(__name__)

@app.route('/')
def hello_world():
    # Handle App Runner health checks (uses Go-http-client user agent)
    user_agent = request.headers.get('User-Agent', '')
    logger.info(f"Root endpoint called with User-Agent: {user_agent}")
    
    if 'Go-http-client' in user_agent:
        logger.info("Health check from App Runner")
        return 'healthy', 200
    
    return 'Hello World from App Runner!', 200

@app.route('/health')
def health():
    logger.info("Health check endpoint called")
    return jsonify({"status": "healthy"}), 200

if __name__ == '__main__':
    port = int(os.getenv('PORT', 8000))
    logger.info(f"Starting Flask application with Waitress on port {port}")
    serve(app, host='0.0.0.0', port=port, threads=4)
