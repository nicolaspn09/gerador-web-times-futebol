import os
import secrets
from PIL import Image # Pillow está no requirements.txt e já corrigimos o erro
from flask import render_template, url_for, flash, redirect, request, Blueprint, current_app
from app import db, bcrypt
from app.models import User, PlayerProfile, Evaluation, Team, TeamMembership
from app.forms import RegistrationForm, LoginForm, PlayerProfileForm, EvaluationForm, TeamForm # Importe todos os forms necessários
from flask_login import login_user, current_user, logout_user, login_required

main = Blueprint('main', __name__)

# Função para salvar imagem
def save_picture(form_picture):
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(form_picture.filename)
    picture_fn = random_hex + f_ext
    picture_path = os.path.join(current_app.root_path, 'static/profile_pics', picture_fn)
    
    # Criar diretório se não existir (garante que a pasta static/profile_pics existe)
    os.makedirs(os.path.dirname(picture_path), exist_ok=True)
    
    output_size = (125, 125)
    img = Image.open(form_picture)
    img.thumbnail(output_size)
    img.save(picture_path)
    
    return picture_fn

@main.route("/")
@main.route("/home")
def home():
    if not current_user.is_authenticated:
        return render_template("home.html", title="Sistema de Avaliação de Jogadores")
    
    # Usuário logado - verificar se tem perfil
    if not current_user.player_profile:
        flash("Você precisa criar um perfil de jogador primeiro.", "info")
        return redirect(url_for("main.create_profile"))
    
    # Verificar se está em um time
    membership = TeamMembership.query.filter_by(
        user_id=current_user.id,
        status='approved'
    ).first()
    
    if not membership:
        # Usuário sem time
        available_teams = Team.query.all()
        return render_template("home.html", title="Home", 
                             user_has_team=False, available_teams=available_teams)
    
    # Usuário com time - mostrar jogadores do time
    team = membership.team
    team_members = TeamMembership.query.filter_by(
        team_id=team.id,
        status='approved'
    ).all()
    
    # Buscar perfis dos jogadores do time
    team_players = []
    for member in team_members:
        if member.user.player_profile:
            # Calcular médias das avaliações
            evaluations = member.user.player_profile.evaluations_received
            if member.user.player_profile.player_type == 'linha':
                attr_list = ['Passe', 'Chute', 'Drible', 'Velocidade', 'Defesa', 'Moral']
            else:
                attr_list = ['Reflexo', 'Defesa', 'Saída do gol', 'Reposição', 'Habilidade']
            
            total_avg = 0
            attr_count = 0
            for attr in attr_list:
                scores = [e.score for e in evaluations if e.attribute == attr]
                if scores:
                    total_avg += sum(scores) / len(scores)
                    attr_count += 1
            
            overall_avg = round(total_avg / attr_count, 1) if attr_count > 0 else 0
            
            team_players.append({
                'profile': member.user.player_profile,
                'overall_avg': overall_avg,
                'can_evaluate': member.user.id != current_user.id
            })
    
    return render_template("home.html", title="Home", 
                         user_has_team=True, team=team, 
                         team_players=team_players, user_role=membership.role)

@main.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_password = bcrypt.generate_password_hash(form.password.data).decode("utf-8")
        user = User(username=form.username.data, email=form.email.data, password=hashed_password)
        db.session.add(user)
        db.session.commit()
        flash("Sua conta foi criada com sucesso! Agora você pode fazer login.", "success")
        return redirect(url_for("main.login"))
    return render_template("register.html", title="Register", form=form)

@main.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and bcrypt.check_password_hash(user.password, form.password.data):
            login_user(user, remember=form.remember.data)
            return redirect(url_for("main.home"))
        else:
            flash("Login sem sucesso. Por favor, verifique o e-mail e a senha.", "danger")
    return render_template("login.html", title="Login", form=form)

@main.route("/logout")
def logout():
    logout_user()
    return redirect(url_for("main.home"))

@main.route("/profile")
@login_required
def profile():
    if not current_user.player_profile:
        flash("Você precisa criar um perfil de jogador primeiro.", "info")
        return redirect(url_for("main.create_profile"))
    
    # Calcular médias das avaliações
    evaluations = current_user.player_profile.evaluations_received
    attributes = {}
    
    if current_user.player_profile.player_type == 'linha':
        attr_list = ['Passe', 'Chute', 'Drible', 'Velocidade', 'Defesa', 'Moral']
    else:
        attr_list = ['Reflexo', 'Defesa', 'Saída do gol', 'Reposição', 'Habilidade']
    
    for attr in attr_list:
        scores = [e.score for e in evaluations if e.attribute == attr]
        attributes[attr] = sum(scores) / len(scores) if scores else 0
    
    return render_template("profile.html", title="Perfil", attributes=attributes)


@main.route("/create_profile", methods=["GET", "POST"])
@login_required
def create_profile():
    if current_user.player_profile:
        return redirect(url_for("main.edit_profile"))
    
    form = PlayerProfileForm()
    if form.validate_on_submit():
        profile_picture = 'default.jpg'
        if form.profile_picture.data:
            profile_picture = save_picture(form.profile_picture.data)
        
        profile = PlayerProfile(
            user_id=current_user.id,
            full_name=form.full_name.data,
            player_type=form.player_type.data,
            position=form.position.data,
            profile_picture=profile_picture
        )
        db.session.add(profile)
        db.session.commit()
        flash("Seu perfil foi criado com sucesso!", "success")
        return redirect(url_for("main.profile"))
    
    return render_template("create_profile.html", title="Criar Perfil", form=form)

@main.route("/edit_profile", methods=["GET", "POST"])
@login_required
def edit_profile():
    if not current_user.player_profile:
        return redirect(url_for("main.create_profile"))
    
    form = PlayerProfileForm()
    if form.validate_on_submit():
        if form.profile_picture.data:
            picture_file = save_picture(form.profile_picture.data)
            current_user.player_profile.profile_picture = picture_file
        
        current_user.player_profile.full_name = form.full_name.data
        current_user.player_profile.player_type = form.player_type.data
        current_user.player_profile.position = form.position.data
        db.session.commit()
        flash("Seu perfil foi atualizado com sucesso!", "success")
        return redirect(url_for("main.profile"))
    elif request.method == 'GET':
        form.full_name.data = current_user.player_profile.full_name
        form.player_type.data = current_user.player_profile.player_type
        form.position.data = current_user.player_profile.position
    
    return render_template("edit_profile.html", title="Editar Perfil", form=form)


@main.route("/evaluate_player/<int:player_id>", methods=["GET", "POST"])
@login_required
def evaluate_player(player_id):
    player = PlayerProfile.query.get_or_404(player_id)
    
    # Verificar se o usuário já avaliou este jogador
    existing_evaluation = Evaluation.query.filter_by(
        evaluator_id=current_user.id,
        evaluated_player_id=player_id
    ).first()
    
    if existing_evaluation:
        flash("Você já avaliou este jogador.", "warning")
        return redirect(url_for("main.home"))
    
    form = EvaluationForm()
    form.evaluated_player_id.data = player_id
    
    if form.validate_on_submit():
        # Determinar quais atributos usar baseado no tipo de jogador
        if player.player_type == 'linha':
            attributes = {
                'Passe': form.passe.data,
                'Chute': form.chute.data,
                'Drible': form.drible.data,
                'Velocidade': form.velocidade.data,
                'Defesa': form.defesa.data,
                'Moral': form.moral.data
            }
        else:  # goleiro
            attributes = {
                'Reflexo': form.reflexo.data,
                'Defesa': form.defesa_goleiro.data,
                'Saída do gol': form.saida_gol.data,
                'Reposição': form.reposicao.data,
                'Habilidade': form.habilidade.data
            }
        
        # Salvar cada atributo como uma avaliação separada
        for attribute, score in attributes.items():
            if score:  # Só salvar se o score foi fornecido
                evaluation = Evaluation(
                    evaluator_id=current_user.id,
                    evaluated_player_id=player_id,
                    attribute=attribute,
                    score=score
                )
                db.session.add(evaluation)
        
        db.session.commit()
        flash(f"Avaliação de {player.full_name} enviada com sucesso!", "success")
        return redirect(url_for("main.home"))
    
    return render_template("evaluate_player.html", title="Avaliar Jogador", form=form, player=player)

@main.route("/player/<int:player_id>")
def view_player(player_id):
    player = PlayerProfile.query.get_or_404(player_id)
    
    # Calcular médias das avaliações
    evaluations = player.evaluations_received
    attributes = {}
    
    if player.player_type == 'linha':
        attr_list = ['Passe', 'Chute', 'Drible', 'Velocidade', 'Defesa', 'Moral']
    else:
        attr_list = ['Reflexo', 'Defesa', 'Saída do gol', 'Reposição', 'Habilidade']
    
    for attr in attr_list:
        scores = [e.score for e in evaluations if e.attribute == attr]
        attributes[attr] = round(sum(scores) / len(scores), 1) if scores else 0
    
    return render_template("view_player.html", title=f"Perfil de {player.full_name}", player=player, attributes=attributes)


@main.route("/create_team", methods=["GET", "POST"])
@login_required
def create_team():
    form = TeamForm()
    if form.validate_on_submit():
        team = Team(
            name=form.name.data,
            description=form.description.data,
            owner_id=current_user.id
        )
        db.session.add(team)
        db.session.commit()
        
        # Criar membership para o dono do time
        membership = TeamMembership(
            user_id=current_user.id,
            team_id=team.id,
            role='owner',
            status='approved'
        )
        db.session.add(membership)
        db.session.commit()
        
        flash(f"Time '{team.name}' criado com sucesso!", "success")
        return redirect(url_for("main.my_team"))
    
    return render_template("create_team.html", title="Criar Time", form=form)

@main.route("/teams")
def teams():
    teams = Team.query.all()
    return render_template("teams.html", title="Times", teams=teams)

@main.route("/join_team/<int:team_id>", methods=["POST"])
@login_required
def join_team(team_id):
    team = Team.query.get_or_404(team_id)
    
    # Verificar se o usuário já tem uma solicitação pendente ou é membro
    existing_membership = TeamMembership.query.filter_by(
        user_id=current_user.id,
        team_id=team_id
    ).first()
    
    if existing_membership:
        if existing_membership.status == 'pending':
            flash("Você já tem uma solicitação pendente para este time.", "warning")
        elif existing_membership.status == 'approved':
            flash("Você já é membro deste time.", "info")
        else:
            flash("Sua solicitação anterior foi rejeitada.", "danger")
        return redirect(url_for("main.teams"))
    
    # Criar nova solicitação
    membership = TeamMembership(
        user_id=current_user.id,
        team_id=team_id,
        role='member',
        status='pending'
    )
    db.session.add(membership)
    db.session.commit()
    
    flash(f"Solicitação para o time '{team.name}' enviada com sucesso!", "success")
    return redirect(url_for("main.teams"))

@main.route("/my_team")
@login_required
def my_team():
    # Buscar o time do usuário (aprovado)
    membership = TeamMembership.query.filter_by(
        user_id=current_user.id,
        status='approved'
    ).first()
    
    if not membership:
        flash("Você não está em nenhum time. Crie um time ou solicite afiliação.", "info")
        return redirect(url_for("main.teams"))
    
    team = membership.team
    team_members = TeamMembership.query.filter_by(
        team_id=team.id,
        status='approved'
    ).all()
    
    pending_requests = []
    if membership.role in ['owner', 'admin']:
        pending_requests = TeamMembership.query.filter_by(
            team_id=team.id,
            status='pending'
        ).all()
    
    return render_template("my_team.html", title="Meu Time", team=team, 
                         team_members=team_members, pending_requests=pending_requests,
                         user_role=membership.role)

@main.route("/approve_request/<int:membership_id>")
@login_required
def approve_request(membership_id):
    membership_request = TeamMembership.query.get_or_404(membership_id)
    
    # Verificar se o usuário tem permissão para aprovar
    user_membership = TeamMembership.query.filter_by(
        user_id=current_user.id,
        team_id=membership_request.team_id,
        status='approved'
    ).first()
    
    if not user_membership or user_membership.role not in ['owner', 'admin']:
        flash("Você não tem permissão para aprovar solicitações.", "danger")
        return redirect(url_for("main.my_team"))
    
    membership_request.status = 'approved'
    db.session.commit()
    
    flash(f"Solicitação de {membership_request.user.username} aprovada!", "success")
    return redirect(url_for("main.my_team"))

@main.route("/reject_request/<int:membership_id>")
@login_required
def reject_request(membership_id):
    membership_request = TeamMembership.query.get_or_404(membership_id)
    
    # Verificar se o usuário tem permissão para rejeitar
    user_membership = TeamMembership.query.filter_by(
        user_id=current_user.id,
        team_id=membership_request.team_id,
        status='approved'
    ).first()
    
    if not user_membership or user_membership.role not in ['owner', 'admin']:
        flash("Você não tem permissão para rejeitar solicitações.", "danger")
        return redirect(url_for("main.my_team"))
    
    membership_request.status = 'rejected'
    db.session.commit()
    
    flash(f"Solicitação de {membership_request.user.username} rejeitada.", "info")
    return redirect(url_for("main.my_team"))

@main.route("/remove_member/<int:membership_id>")
@login_required
def remove_member(membership_id):
    membership = TeamMembership.query.get_or_404(membership_id)
    
    # Verificar se o usuário tem permissão para remover membros
    user_membership = TeamMembership.query.filter_by(
        user_id=current_user.id,
        team_id=membership.team_id,
        status='approved'
    ).first()
    
    if not user_membership or user_membership.role not in ['owner', 'admin']:
        flash("Você não tem permissão para remover membros.", "danger")
        return redirect(url_for("main.my_team"))
    
    # Não permitir que o dono seja removido
    if membership.role == 'owner':
        flash("O dono do time não pode ser removido.", "danger")
        return redirect(url_for("main.my_team"))
    
    db.session.delete(membership)
    db.session.commit()
    
    flash(f"Membro {membership.user.username} removido do time.", "info")
    return redirect(url_for("main.my_team"))

@main.route("/promote_member/<int:membership_id>")
@login_required
def promote_member(membership_id):
    membership = TeamMembership.query.get_or_404(membership_id)
    
    # Verificar se o usuário é o dono do time
    user_membership = TeamMembership.query.filter_by(
        user_id=current_user.id,
        team_id=membership.team_id,
        status='approved'
    ).first()
    
    if not user_membership or user_membership.role != 'owner':
        flash("Apenas o dono do time pode promover membros a administradores.", "danger")
        return redirect(url_for("main.my_team"))
    
    membership.role = 'admin'
    db.session.commit()
    
    flash(f"{membership.user.username} promovido a administrador!", "success")
    return redirect(url_for("main.my_team"))