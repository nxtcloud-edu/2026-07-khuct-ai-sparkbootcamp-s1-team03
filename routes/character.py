"""팀원 B: 캐릭터/그림 관련 기능 (스켈레톤)"""

from flask import Blueprint, render_template, session, redirect, url_for

char_bp = Blueprint('character', __name__, template_folder='../templates/character')


@char_bp.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    return render_template('character_index.html')
