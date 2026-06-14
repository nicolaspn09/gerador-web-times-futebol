from datetime import datetime
from app import db, login_manager # Estas importações agora funcionam 
from flask_login import UserMixin

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(60), nullable=False) # Campo correto é 'password'
    is_master = db.Column(db.Boolean, default=False)
    player_profile = db.relationship('PlayerProfile', backref='user', uselist=False)
    teams_owned = db.relationship('Team', backref='owner', lazy=True)
    team_memberships = db.relationship('TeamMembership', backref='user', lazy=True)

    def __repr__(self):
        return f"User('{self.username}', '{self.email}', 'Master: {self.is_master}')"

class PlayerProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    player_type = db.Column(db.String(20), nullable=False) # 'linha' or 'goleiro'
    position = db.Column(db.String(50), nullable=False)
    profile_picture = db.Column(db.String(20), nullable=True, default='default.jpg')
    evaluations_received = db.relationship('Evaluation', backref='evaluated_player', lazy=True)

    def __repr__(self):
        return f"PlayerProfile('{self.full_name}', '{self.player_type}', '{self.position}')"

class Evaluation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    evaluator_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    evaluated_player_id = db.Column(db.Integer, db.ForeignKey('player_profile.id'), nullable=False)
    attribute = db.Column(db.String(50), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    date_posted = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def __repr__(self):
        return f"Evaluation('{self.evaluator_id}', '{self.evaluated_player_id}', '{self.attribute}', '{self.score}')"

class Team(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    memberships = db.relationship('TeamMembership', backref='team', lazy=True)

    def __repr__(self):
        return f"Team('{self.name}', Owner: '{self.owner_id}')"

class TeamMembership(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    team_id = db.Column(db.Integer, db.ForeignKey('team.id'), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='member') # 'member', 'admin', 'owner'
    status = db.Column(db.String(20), nullable=False, default='pending') # 'pending', 'approved', 'rejected'

    __table_args__ = (db.UniqueConstraint('user_id', 'team_id', name='_user_team_uc'),)

    def __repr__(self):
        return f"TeamMembership(User: '{self.user_id}', Team: '{self.team_id}', Role: '{self.role}', Status: '{self.status}')"