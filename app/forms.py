from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SubmitField, BooleanField, SelectField, TextAreaField, IntegerField, HiddenField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError, NumberRange
from app.models import User # Mantenha esta importação aqui para validação

class RegistrationForm(FlaskForm):
    username = StringField("Nome de Usuário",
                           validators=[DataRequired(), Length(min=2, max=20)])
    email = StringField("Email",
                        validators=[DataRequired(), Email()])
    password = PasswordField("Senha", validators=[DataRequired()])
    confirm_password = PasswordField("Confirmar Senha",
                                     validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Registrar")

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError("Esse nome de usuário já existe. Por favor, escolha um diferente.")

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError("Esse email já está registrado. Por favor, escolha um diferente.")

class LoginForm(FlaskForm):
    email = StringField("Email",
                        validators=[DataRequired(), Email()])
    password = PasswordField("Senha", validators=[DataRequired()])
    remember = BooleanField("Lembrar-me")
    submit = SubmitField("Login")

class PlayerProfileForm(FlaskForm):
    full_name = StringField("Nome Completo",
                           validators=[DataRequired(), Length(min=2, max=100)])
    player_type = SelectField("Tipo de Jogador",
                             choices=[('linha', 'Jogador de Linha'), ('goleiro', 'Goleiro')],
                             validators=[DataRequired()])
    position = StringField("Posição",
                          validators=[DataRequired(), Length(min=2, max=50)])
    profile_picture = FileField("Foto de Perfil",
                               validators=[FileAllowed(['jpg', 'png', 'jpeg'])])
    submit = SubmitField("Salvar Perfil")

class EvaluationForm(FlaskForm):
    evaluated_player_id = HiddenField("ID do Jogador Avaliado", validators=[DataRequired()])
    
    # Atributos para jogadores de linha
    passe = IntegerField("Passe", validators=[NumberRange(min=1, max=10)])
    chute = IntegerField("Chute", validators=[NumberRange(min=1, max=10)])
    drible = IntegerField("Drible", validators=[NumberRange(min=1, max=10)])
    velocidade = IntegerField("Velocidade", validators=[NumberRange(min=1, max=10)])
    defesa = IntegerField("Defesa", validators=[NumberRange(min=1, max=10)])
    moral = IntegerField("Moral", validators=[NumberRange(min=1, max=10)])
    
    # Atributos para goleiros
    reflexo = IntegerField("Reflexo", validators=[NumberRange(min=1, max=10)])
    defesa_goleiro = IntegerField("Defesa", validators=[NumberRange(min=1, max=10)])
    saida_gol = IntegerField("Saída do Gol", validators=[NumberRange(min=1, max=10)])
    reposicao = IntegerField("Reposição", validators=[NumberRange(min=1, max=10)])
    habilidade = IntegerField("Habilidade", validators=[NumberRange(min=1, max=10)])
    
    submit = SubmitField("Enviar Avaliação")

class TeamForm(FlaskForm):
    name = StringField("Nome do Time",
                      validators=[DataRequired(), Length(min=2, max=100)])
    description = TextAreaField("Descrição do Time")
    submit = SubmitField("Criar Time")

class JoinTeamForm(FlaskForm):
    team_id = HiddenField("ID do Time", validators=[DataRequired()])
    submit = SubmitField("Solicitar Afiliação")