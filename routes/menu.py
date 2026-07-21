"""팀원 C: 메뉴/대시보드 관련 기능 (스켈레톤)"""

from flask import Blueprint, render_template, session, redirect, url_for

menu_bp = Blueprint('menu', __name__, template_folder='../templates/menu')


@menu_bp.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    return render_template('menu_index.html')
