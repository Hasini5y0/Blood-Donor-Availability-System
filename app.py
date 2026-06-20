from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///blood_donation.db'
db = SQLAlchemy(app)

# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    phone_number = db.Column(db.String(20), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    address = db.Column(db.String(255), nullable=False)
    blood_type = db.Column(db.String(10))
    is_donor = db.Column(db.Boolean, default=False)
    last_donation = db.Column(db.Date)
    requests_sent = db.relationship('BloodRequest', backref='requester', lazy=True, foreign_keys='BloodRequest.requester_id')
    requests_received = db.relationship('BloodRequest', backref='donor', lazy=True, foreign_keys='BloodRequest.donor_id')

class BloodRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    requester_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    donor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, accepted, denied
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

with app.app_context():
    db.create_all()

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET', 'POST'])
# Already good server-side logic
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        phone_number = request.form['phone_number']
        age = request.form['age']
        address = request.form['address']
        blood_type = request.form['blood_type']
        is_donor = 'is_donor' in request.form

        # Optional: Server-side phone number length check
        if len(phone_number) != 10 or not phone_number.isdigit():
            flash('Phone number must be exactly 10 digits.')
            return render_template('register.html')

        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            phone_number=phone_number,
            age=int(age),
            address=address,
            blood_type=blood_type,
            is_donor=is_donor
        )

        try:
            db.session.add(user)
            db.session.commit()
            flash('Registration successful!')
            return redirect(url_for('login'))
        except:
            flash('Registration failed. Username or email already exists.')

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            flash('Logged in successfully!')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('Logged out successfully!')
    return redirect(url_for('home'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    return render_template('dashboard.html', user=user)

@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        user.username = request.form['username']
        user.email = request.form['email']
        user.phone_number = request.form['phone_number']
        user.age = int(request.form['age'])
        user.address = request.form['address']
        user.blood_type = request.form['blood_type']
        
        try:
            db.session.commit()
            flash('Profile updated successfully!')
        except:
            flash('Error updating profile.')
            db.session.rollback()
    
    return render_template('profile.html', user=user)

@app.route('/search')
def search():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    blood_type = request.args.get('blood_type')
    donors = User.query.filter_by(is_donor=True)
    if blood_type:
        donors = donors.filter_by(blood_type=blood_type)
    
    return render_template('search.html', donors=donors.all())

@app.route('/help')
def help():
    return render_template('help.html')

@app.route('/requests')
def requests():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    return render_template('requests.html', user=user)

@app.route('/request_blood/<int:donor_id>', methods=['POST'])
def request_blood(donor_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    blood_request = BloodRequest(
        requester_id=session['user_id'],
        donor_id=donor_id
    )
    
    try:
        db.session.add(blood_request)
        db.session.commit()
        flash('Blood request sent successfully!')
    except:
        flash('Error sending blood request.')
        db.session.rollback()
    
    return redirect(url_for('requests'))

@app.route('/handle_request/<int:request_id>/<action>', methods=['POST'])
def handle_request(request_id, action):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    blood_request = BloodRequest.query.get_or_404(request_id)
    
    if blood_request.donor_id != session['user_id']:
        flash('Unauthorized action.')
        return redirect(url_for('requests'))
    
    if action == 'accept':
        blood_request.status = 'accepted'
        flash('Blood request accepted!')
    elif action == 'deny':
        blood_request.status = 'denied'
        flash('Blood request denied.')
    
    try:
        db.session.commit()
    except:
        flash('Error updating request status.')
        db.session.rollback()
    
    return redirect(url_for('requests'))

if __name__ == '__main__':
    app.run(debug=True)