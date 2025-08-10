from flask import Flask, render_template, request, redirect, url_for, send_file
from flask_sqlalchemy import SQLAlchemy
import os, random, string, base64
from fpdf import FPDF

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///votes.db'
app.config['UPLOAD_FOLDER'] = 'static'
db = SQLAlchemy(app)

# ======= DATABASE MODELS =======
class ElectionInfo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.String(300), nullable=False)

class Candidate(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    position = db.Column(db.String(100), nullable=False)
    photo = db.Column(db.String(200), nullable=False)
    votes = db.Column(db.Integer, default=0)

class Voter(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fullname = db.Column(db.String(100), nullable=False)
    birthdate = db.Column(db.String(20), nullable=False)
    token = db.Column(db.String(20), unique=True, nullable=False)
    photo = db.Column(db.String(200), nullable=False)
    has_voted = db.Column(db.Boolean, default=False)

# ======= GLOBAL PASSWORD =======
ADMIN_PASSWORD = "21072003"

# ======= ADMIN PANEL =======
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':
        if request.form.get('password') == ADMIN_PASSWORD:
            candidates = Candidate.query.all()
            voters = Voter.query.all()
            election = ElectionInfo.query.first()
            return render_template('main.html', page='admin', candidates=candidates, voters=voters, election=election)
        else:
            return "❌ Wrong password!"
    return render_template('main.html', page='admin_login')

@app.route('/set_description', methods=['POST'])
def set_description():
    desc = request.form['description']
    election = ElectionInfo.query.first()
    if election:
        election.description = desc
    else:
        election = ElectionInfo(description=desc)
        db.session.add(election)
    db.session.commit()
    return redirect('/admin')

@app.route('/add_candidate', methods=['POST'])
def add_candidate():
    name = request.form['name']
    position = request.form['position']
    photo = request.files['photo']
    photo_path = os.path.join(app.config['UPLOAD_FOLDER'], photo.filename)
    photo.save(photo_path)
    candidate = Candidate(name=name, position=position, photo=photo.filename)
    db.session.add(candidate)
    db.session.commit()
    return redirect('/admin')

@app.route('/delete_candidate/<int:id>')
def delete_candidate(id):
    candidate = Candidate.query.get(id)
    if candidate:
        db.session.delete(candidate)
        db.session.commit()
    return redirect('/admin')

@app.route('/delete_voter/<int:id>')
def delete_voter(id):
    voter = Voter.query.get(id)
    if voter:
        db.session.delete(voter)
        db.session.commit()
    return redirect('/admin')

@app.route('/register_voter', methods=['POST'])
def register_voter():
    fullname = request.form['fullname']
    birthdate = request.form['birthdate']
    image_data = request.form['photo_data']
    photo_filename = fullname.replace(" ", "_") + "_voter.png"
    photo_path = os.path.join(app.config['UPLOAD_FOLDER'], photo_filename)
    with open(photo_path, "wb") as f:
        f.write(base64.b64decode(image_data.split(",")[1]))

    token = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    voter = Voter(fullname=fullname, birthdate=birthdate, token=token, photo=photo_filename)
    db.session.add(voter)
    db.session.commit()

    # Toa PDF ID
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=16)
    pdf.cell(0, 10, "Voter ID", ln=True, align='C')
    pdf.image(photo_path, x=80, y=30, w=50)
    pdf.ln(60)
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 10, f"Full Name: {fullname}", ln=True)
    pdf.cell(0, 10, f"Birthdate: {birthdate}", ln=True)
    pdf.cell(0, 10, f"Token: {token}", ln=True)
    pdf.output("static/voter_id.pdf")

    return send_file("static/voter_id.pdf", as_attachment=True)

# ======= VOTER LOGIN & VOTING =======
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        token = request.form['token'].strip().upper()
        birthdate = request.form['birthdate'].strip()
        voter = Voter.query.filter_by(token=token, birthdate=birthdate).first()
        if voter:
            if voter.has_voted:
                return redirect(url_for('results', voter_id=voter.id))
            else:
                return redirect(url_for('vote', voter_id=voter.id))
        else:
            return "❌ Token au tarehe ya kuzaliwa sio sahihi!"
    election = ElectionInfo.query.first()
    return render_template('main.html', page='login', election=election)

@app.route('/vote/<int:voter_id>', methods=['GET', 'POST'])
def vote(voter_id):
    voter = Voter.query.get(voter_id)
    if voter.has_voted:
        return redirect(url_for('results', voter_id=voter.id))
    if request.method == 'POST':
        candidate_id = request.form['candidate']
        candidate = Candidate.query.get(candidate_id)
        if not voter.has_voted:
            candidate.votes += 1
            voter.has_voted = True
            db.session.commit()
        return redirect(url_for('results', voter_id=voter.id))
    candidates = Candidate.query.all()
    election = ElectionInfo.query.first()
    return render_template('main.html', page='vote', voter=voter, candidates=candidates, election=election)

@app.route('/results')
@app.route('/results/<int:voter_id>')
def results(voter_id=None):
    candidates = Candidate.query.all()
    election = ElectionInfo.query.first()
    return render_template('main.html', page='results', candidates=candidates, election=election)

# ======= RUN =======
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=5000)
