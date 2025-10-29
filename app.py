from flask import Flask, request, jsonify
from datetime import datetime, timedelta
import os
import json

app = Flask(__name__)

# Simple file-based storage (Render has ephemeral storage, but works for demo)
STORAGE_FILE = 'subscriptions.json'

def load_subscriptions():
    try:
        with open(STORAGE_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_subscriptions(subscriptions):
    with open(STORAGE_FILE, 'w') as f:
        json.dump(subscriptions, f)

@app.route('/api/register', methods=['POST'])
def register_subscription():
    try:
        data = request.json
        order_tracking_id = data.get('order_tracking_id')
        customer_email = data.get('customer_email')
        plan_name = data.get('plan_name')
        amount_paid = data.get('amount_paid')
        
        if not all([order_tracking_id, customer_email, plan_name]):
            return jsonify({'success': False, 'error': 'Missing required fields'}), 400
        
        subscriptions = load_subscriptions()
        
        subscriptions[order_tracking_id] = {
            'customer_email': customer_email,
            'plan_name': plan_name,
            'amount_paid': amount_paid,
            'payment_status': data.get('payment_status', 'COMPLETED'),
            'registered_at': datetime.utcnow().isoformat(),
            'expires_at': (datetime.utcnow() + timedelta(days=30)).isoformat()
        }
        
        save_subscriptions(subscriptions)
        
        print(f"✅ Cloud: Registered subscription {order_tracking_id} for {customer_email}")
        return jsonify({
            'success': True, 
            'message': 'Subscription registered successfully',
            'order_tracking_id': order_tracking_id
        })
        
    except Exception as e:
        print(f"❌ Cloud registration error: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/validate', methods=['POST'])
def validate_subscription():
    try:
        data = request.json
        order_tracking_id = data.get('order_tracking_id')
        customer_email = data.get('customer_email')
        
        if not order_tracking_id or not customer_email:
            return jsonify({'valid': False, 'reason': 'Missing order_tracking_id or customer_email'})
        
        subscriptions = load_subscriptions()
        subscription = subscriptions.get(order_tracking_id)
        
        if not subscription:
            return jsonify({'valid': False, 'reason': 'Subscription not found'})
        
        if subscription['customer_email'] != customer_email:
            return jsonify({'valid': False, 'reason': 'Email does not match subscription'})
        
        # Check if subscription is still valid
        expires_at = datetime.fromisoformat(subscription['expires_at'])
        if datetime.utcnow() > expires_at:
            return jsonify({'valid': False, 'reason': 'Subscription has expired'})
        
        print(f"✅ Cloud: Validated subscription {order_tracking_id} for {customer_email}")
        return jsonify({
            'valid': True,
            'plan_name': subscription['plan_name'],
            'expiry_date': subscription['expires_at'],
            'recovered_from': 'cloud_service',
            'customer_email': subscription['customer_email']
        })
        
    except Exception as e:
        print(f"❌ Cloud validation error: {str(e)}")
        return jsonify({'valid': False, 'reason': f'Validation error: {str(e)}'})

@app.route('/api/subscriptions', methods=['GET'])
def list_subscriptions():
    """Debug endpoint to see all subscriptions"""
    subscriptions = load_subscriptions()
    return jsonify({
        'total_subscriptions': len(subscriptions),
        'subscriptions': subscriptions
    })

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'service': 'Cloud Subscription Service'})

@app.route('/')
def home():
    return '''
    <h1>Cloud Subscription Service</h1>
    <p>This service manages pharmacy backup subscriptions.</p>
    <ul>
        <li><a href="/api/health">Health Check</a></li>
        <li><a href="/api/subscriptions">View Subscriptions</a></li>
    </ul>
    '''