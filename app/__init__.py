import urllib.request
import urllib.error
from datetime import datetime

from flask import Flask, request, redirect, url_for, render_template_string, session
from pydantic import ValidationError
from werkzeug.security import check_password_hash, generate_password_hash

from .auth import admin_required, is_admin, login_required
from .config import load_config
from .models import (
    AdoptionStatus,
    AnimalCreate,
    AnimalUpdate,
    LocationType,
    UserCreate,
    VeterinarianCreate,
)
from .repositories import (
    get_animal_repository,
    get_user_repository,
    get_vet_repository,
)
from .routes.animals import animals_bp
from .storage import get_photo_storage_service


DEFAULT_LOGIN_EMAIL = "admin@petcare.pt"
DEFAULT_LOGIN_PASSWORD = "PetCare123!"


HOME_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt">
  <head>
    <meta charset="UTF-8" />
    <title>PetCare - Inicio</title>
    <style>
      body {
        font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        background: #0f172a;
        margin: 0;
        min-height: 100vh;
        display: flex;
        align-items: center;
        justify-content: center;
      }
      .shell {
        background: #020617;
        border-radius: 18px;
        padding: 24px 28px;
        width: min(900px, 94vw);
        box-shadow: 0 25px 80px rgba(15,23,42,.9);
        color: #e5e7eb;
      }
      .shell-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 16px;
      }
      .dots {
        display: flex;
        gap: 6px;
      }
      .dot {
        width: 10px;
        height: 10px;
        border-radius: 999px;
      }
      .dot.red { background: #f97373; }
      .dot.amber { background: #fbbf24; }
      .dot.green { background: #22c55e; }
      .shell-title {
        font-size: 13px;
        color: #9ca3af;
      }
      h1 {
        font-size: 24px;
        margin: 0 0 8px;
        color: #f9fafb;
      }
      p.sub {
        margin: 0 0 20px;
        font-size: 14px;
        color: #9ca3af;
      }
      .grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 14px;
        margin-top: 8px;
      }
      .card {
        background: #020617;
        border-radius: 12px;
        border: 1px solid #1e293b;
        padding: 14px 16px 16px;
        display: flex;
        flex-direction: column;
        gap: 6px;
      }
      .card h2 {
        margin: 0;
        font-size: 15px;
        color: #e5e7eb;
      }
      .card p {
        margin: 0;
        font-size: 13px;
        color: #9ca3af;
      }
      .card button {
        margin-top: 8px;
        align-self: flex-start;
        background: #2563eb;
        border: none;
        color: white;
        padding: 6px 14px;
        border-radius: 999px;
        font-size: 13px;
        cursor: pointer;
      }
      .card button.secondary {
        background: #111827;
        border: 1px solid #374151;
      }
      a {
        text-decoration: none;
      }

      .section-title {
        margin-top: 22px;
        font-size: 14px;
        color: #cbd5e1;
        letter-spacing: .02em;
      }
      .gallery {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
        gap: 10px;
        margin-top: 10px;
      }
      .pet {
        border-radius: 14px;
        border: 1px solid #1e293b;
        background: rgba(2,6,23,0.7);
        overflow: hidden;
        transition: transform .12s ease, box-shadow .12s ease, border-color .12s ease;
      }
      .pet:hover {
        transform: translateY(-2px);
        box-shadow: 0 18px 50px rgba(37,99,235,.25);
        border-color: rgba(99,102,241,.55);
      }
      .pet-img {
        height: 120px;
        background: linear-gradient(135deg, rgba(56,189,248,.18), rgba(99,102,241,.12));
        display: flex;
        align-items: center;
        justify-content: center;
      }
      .pet-img img {
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
      }
      .pet-body {
        padding: 8px 10px 10px;
      }
      .pet-name {
        font-size: 14px;
        font-weight: 700;
        color: #f9fafb;
        margin: 0;
        line-height: 1.2;
      }
      .pet-meta {
        margin-top: 4px;
        font-size: 12px;
        color: #9ca3af;
      }
    </style>
  </head>
  <body>
    <div class="shell">
      <div class="shell-header">
        <div class="dots">
          <div class="dot red"></div>
          <div class="dot amber"></div>
          <div class="dot green"></div>
        </div>
        <div class="shell-title">PetCare Cloud Console</div>
      </div>
      <h1>Bem-vindo a gestao PetCare</h1>
      <p class="sub">
        Escolhe um modulo para comecar a trabalhar com os animais resgatados, estados de adocao
        e documentacao na cloud.
      </p>
      <div class="grid">
        <div class="card">
          <h2>Gestao de animais</h2>
          <p>Registar novos animais, atualizar microchip, estados de adocao e localizacoes.</p>
          <a href="{{ url_for('animals_page') }}"><button>Ir para gestao de animais</button></a>
        </div>
        <div class="card">
          <h2>Medicos veterinarios</h2>
          <p>Gerir a lista de medicos para os associar aos animais e registos clinicos.</p>
          <a href="{{ url_for('vets_page') }}"><button class="secondary">Configurar medicos</button></a>
        </div>
        <div class="card">
          <h2>Documentos & imagens</h2>
          <p>Associar documentos clinicos e fotos (integracao futura com Azure Blob Storage).</p>
          <button class="secondary" disabled>Brevemente</button>
        </div>
      </div>

      <div class="section-title">Animais dispon&iacute;veis para ado&ccedil;&atilde;o</div>
      <div class="gallery">
        {% if not available_animals %}
          <div style="color:#9ca3af; font-size:13px;">Ainda nao ha animais marcados como disponiveis.</div>
        {% else %}
          {% for a in available_animals %}
            <a href="{{ url_for('animal_detail', animal_id=a.id) }}" class="pet">
              <div class="pet-img">
                {% if a.photo_urls and a.photo_urls[0] %}
                  <img src="{{ a.photo_urls[0] }}" alt="Foto de {{ a.name }}" />
                {% else %}
                  <div style="font-size:12px; color:#cbd5e1;">Sem foto</div>
                {% endif %}
              </div>
              <div class="pet-body">
                <p class="pet-name">{{ a.name }}</p>
                <div class="pet-meta">{{ a.species }}{% if a.breed %} - {{ a.breed }}{% endif %}</div>
              </div>
            </a>
          {% endfor %}
        {% endif %}
      </div>
    </div>
  </body>
</html>
"""


ANIMALS_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt">
  <head>
    <meta charset="UTF-8" />
    <title>PetCare - Animais</title>
    <style>
      :root {
        --bg: #f7efe4;
        --panel: rgba(255,252,247,0.95);
        --ink: #1f2937;
        --muted: #6b7280;
        --line: #eadfce;
        --teal: #0f766e;
      }
      body {
        font-family: "Segoe UI", sans-serif;
        margin: 0;
        min-height: 100vh;
        color: var(--ink);
        background:
          radial-gradient(circle at top left, rgba(15,118,110,0.14), transparent 24%),
          radial-gradient(circle at bottom right, rgba(234,88,12,0.14), transparent 26%),
          linear-gradient(135deg, #fff9f1, var(--bg));
      }
      .page { max-width: 1120px; margin: 0 auto; padding: 34px 18px 42px; }
      .hero {
        background: linear-gradient(135deg, rgba(15,118,110,0.98), rgba(17,94,89,0.95));
        color: white;
        border-radius: 30px;
        padding: 28px;
        box-shadow: 0 28px 70px rgba(15,118,110,0.2);
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 18px;
      }
      .hero h1 { margin: 0; font-size: 26px; }
      .hero p { margin: 6px 0 0; color: rgba(255,255,255,0.82); font-size: 14px; }
      .back-btn {
        display: inline-flex;
        align-items: center;
        padding: 12px 18px;
        border-radius: 999px;
        text-decoration: none;
        background: rgba(255,255,255,0.12);
        border: 1px solid rgba(255,255,255,0.18);
        color: white;
        font-size: 14px;
        font-weight: 700;
        white-space: nowrap;
      }
      .section-title {
        margin: 28px 0 16px;
        font-size: 15px;
        color: #7c2d12;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        font-weight: 700;
      }
      .grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
        gap: 20px;
      }
      .animal-card {
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 20px;
        overflow: hidden;
        box-shadow: 0 14px 34px rgba(120,53,15,0.08);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
        display: flex;
        flex-direction: column;
      }
      .animal-card:hover { transform: translateY(-4px); box-shadow: 0 22px 48px rgba(120,53,15,0.13); }
      .animal-photo {
        width: 100%;
        aspect-ratio: 4 / 3;
        object-fit: contain;
        display: block;
        background: #f8faf8;
      }
      .animal-photo-placeholder {
        width: 100%;
        aspect-ratio: 4 / 3;
        display: flex;
        align-items: center;
        justify-content: center;
        background: linear-gradient(135deg, #f0fdf4, #dcfce7);
        font-size: 56px;
      }
      .animal-info {
        padding: 14px 16px 16px;
        flex: 1;
        display: flex;
        flex-direction: column;
      }
      .animal-name {
        font-size: 17px;
        font-weight: 700;
        color: var(--ink);
        margin: 0 0 4px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .animal-species {
        font-size: 13px;
        color: var(--muted);
        margin: 0 0 10px;
      }
      .status-tag {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 11px;
        font-weight: 700;
        background: #f0fdf4;
        color: #15803d;
        border: 1px solid #bbf7d0;
        margin-bottom: 12px;
        align-self: flex-start;
      }
      .status-tag.tratamento { background: #fff7ed; color: #c2410c; border-color: #fed7aa; }
      .status-tag.adotado    { background: #eff6ff; color: #1d4ed8; border-color: #bfdbfe; }
      .status-tag.reservado  { background: #fdf4ff; color: #7e22ce; border-color: #e9d5ff; }
      .card-actions { margin-top: auto; display: flex; gap: 8px; }
      .btn-detail {
        flex: 1;
        text-align: center;
        padding: 9px 12px;
        border-radius: 12px;
        background: var(--teal);
        color: white;
        text-decoration: none;
        font-size: 13px;
        font-weight: 700;
      }
      .btn-edit {
        padding: 9px 12px;
        border-radius: 12px;
        background: #fffbeb;
        color: #92400e;
        border: 1px solid #fde68a;
        font-size: 13px;
        font-weight: 700;
        text-decoration: none;
      }
      .btn-delete {
        padding: 9px 12px;
        border-radius: 12px;
        background: #fef2f2;
        color: #b91c1c;
        border: 1px solid #fecaca;
        font-size: 13px;
        font-weight: 700;
        cursor: pointer;
      }
      .empty {
        grid-column: 1/-1;
        text-align: center;
        padding: 40px;
        color: var(--muted);
        background: var(--panel);
        border-radius: 20px;
        border: 1px solid var(--line);
      }
    </style>
  </head>
  <body>
    <main class="page">
      <div class="hero">
        <div>
          <h1>Animais registados</h1>
          <p>{{ animals|length }} animal{% if animals|length != 1 %}is{% endif %} no sistema</p>
        </div>
        <a class="back-btn" href="{{ url_for('dashboard') }}">&larr; Painel</a>
      </div>

      <div class="section-title">Todos os animais</div>
      <div class="grid">
        {% if not animals %}
          <div class="empty">Nenhum animal registado ainda.</div>
        {% else %}
          {% for a in animals %}
            <div class="animal-card">
              {% if a.photo_urls and a.photo_urls|length > 0 %}
                <img class="animal-photo" src="{{ a.photo_urls[0] }}" alt="Foto de {{ a.name }}" />
              {% else %}
                <div class="animal-photo-placeholder">
                  {% if format_species(a.species) == 'Cão' %}🐶{% elif format_species(a.species) == 'Gato' %}🐱{% else %}🐾{% endif %}
                </div>
              {% endif %}
              <div class="animal-info">
                <div class="animal-name">{{ a.name }}</div>
                <div class="animal-species">{{ format_species(a.species) }}{% if a.breed %} · {{ a.breed }}{% endif %}{% if a.age_years is not none %} · {{ a.age_years }} anos{% endif %}</div>
                {% set s = a.adoption_status.value if a.adoption_status.value is defined else a.adoption_status %}
                {% if s == 'available' %}
                  <span class="status-tag">Dispon&iacute;vel</span>
                {% elif s == 'in_treatment' %}
                  <span class="status-tag tratamento">Em tratamento</span>
                {% elif s == 'adopted' %}
                  <span class="status-tag adotado">Adotado</span>
                {% elif s == 'reserved' %}
                  <span class="status-tag reservado">Reservado</span>
                {% else %}
                  <span class="status-tag">{{ format_status(a.adoption_status) }}</span>
                {% endif %}
                <div class="card-actions">
                  <a class="btn-detail" href="{{ url_for('animal_detail', animal_id=a.id) }}">Ver ficha</a>
                  {% if is_admin_user %}
                    <a class="btn-edit" href="{{ url_for('edit_animal_page', animal_id=a.id) }}">&#x270F;</a>
                    <form method="post" action="{{ url_for('delete_animal_page', animal_id=a.id) }}" onsubmit="return confirm('Tem a certeza que quer remover ' + '{{ a.name }}' + '?')">
                      <button class="btn-delete" type="submit">&#x1F5D1;</button>
                    </form>
                  {% endif %}
                </div>
              </div>
            </div>
          {% endfor %}
        {% endif %}
      </div>
    </main>
  </body>
</html>
"""


AVAILABLE_ANIMALS_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt">
  <head>
    <meta charset="UTF-8" />
    <title>PetCare - Adocao</title>
    <style>
      :root {
        --bg: #f7efe4;
        --panel: rgba(255, 252, 247, 0.95);
        --ink: #1f2937;
        --muted: #6b7280;
        --line: #eadfce;
        --orange: #ea580c;
        --soft: #fff7ed;
      }
      body {
        font-family: "Segoe UI", sans-serif;
        margin: 0;
        min-height: 100vh;
        background:
          radial-gradient(circle at top left, rgba(15,118,110,0.14), transparent 24%),
          radial-gradient(circle at bottom right, rgba(234,88,12,0.14), transparent 26%),
          linear-gradient(135deg, #fff9f1, var(--bg));
        color: var(--ink);
      }
      .page {
        max-width: 1120px;
        margin: 0 auto;
        padding: 34px 18px 42px;
      }
      .hero {
        background: linear-gradient(135deg, rgba(15,118,110,0.98), rgba(17,94,89,0.95));
        color: white;
        border-radius: 30px;
        padding: 28px;
        box-shadow: 0 28px 70px rgba(15,118,110,0.2);
      }
      .hero-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 18px;
      }
      .hero h1 {
        margin: 0;
        font-size: 34px;
      }
      .hero p {
        margin: 10px 0 0;
        color: rgba(255,255,255,0.84);
        font-size: 15px;
        line-height: 1.7;
        max-width: 620px;
      }
      .back-btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 12px 18px;
        border-radius: 999px;
        text-decoration: none;
        background: rgba(255,255,255,0.12);
        border: 1px solid rgba(255,255,255,0.18);
        color: white;
        font-size: 14px;
        font-weight: 700;
      }
      .summary {
        margin-top: 22px;
        display: inline-flex;
        padding: 14px 18px;
        border-radius: 18px;
        background: rgba(255,255,255,0.1);
        border: 1px solid rgba(255,255,255,0.12);
        font-size: 15px;
        font-weight: 700;
      }
      .grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(270px, 1fr));
        gap: 18px;
        margin-top: 22px;
      }
      .animal-card {
        display: block;
        text-decoration: none;
        color: inherit;
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 24px;
        padding: 20px;
        box-shadow: 0 18px 42px rgba(120,53,15,0.08);
      }
      .animal-name {
        margin: 0;
        font-size: 22px;
        color: var(--ink);
      }
      .animal-species {
        margin-top: 5px;
        color: var(--muted);
        font-size: 14px;
      }
      .tag {
        display: inline-flex;
        align-items: center;
        padding: 7px 11px;
        border-radius: 999px;
        background: var(--soft);
        color: var(--orange);
        font-size: 12px;
        font-weight: 700;
        margin-top: 12px;
      }
      .meta {
        margin-top: 14px;
        color: var(--muted);
        font-size: 14px;
        line-height: 1.7;
      }
      .empty {
        margin-top: 22px;
        background: var(--panel);
        border: 1px solid var(--line);
        border-radius: 24px;
        padding: 30px;
        text-align: center;
        color: var(--muted);
        font-size: 15px;
      }
    </style>
  </head>
  <body>
    <main class="page">
      <section class="hero">
        <div class="hero-top">
          <div>
            <h1>Animais dispon&iacute;veis para ado&ccedil;&atilde;o</h1>
            <p>
              Aqui v&ecirc;s apenas os animais que est&atilde;o marcados como dispon&iacute;veis para
              ado&ccedil;&atilde;o na plataforma.
            </p>
          </div>
          <a class="back-btn" href="{{ url_for('dashboard') }}">Voltar ao painel</a>
        </div>
        <div class="summary">{{ animals|length }} animais dispon&iacute;veis</div>
      </section>

      {% if not animals %}
        <div class="empty">De momento n&atilde;o existem animais dispon&iacute;veis para ado&ccedil;&atilde;o.</div>
      {% else %}
        <section class="grid">
          {% for a in animals %}
            <a class="animal-card" href="{{ url_for('animal_detail', animal_id=a.id) }}">
              <h2 class="animal-name">{{ a.name }}</h2>
              <div class="animal-species">{{ format_species(a.species) }}{% if a.breed %} - {{ a.breed }}{% endif %}</div>
              <div class="tag">Dispon&iacute;vel para ado&ccedil;&atilde;o</div>
              <div class="meta">
                ID: {{ a.id }}<br />
                {% if a.age_years is not none %}Idade: {{ a.age_years }} anos<br />{% endif %}
                Local: {{ format_location(a.location_type) }}{% if a.location_description %} - {{ a.location_description }}{% endif %}
              </div>
            </a>
          {% endfor %}
        </section>
      {% endif %}
    </main>
  </body>
</html>
"""


NEW_ANIMAL_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt">
  <head>
    <meta charset="UTF-8" />
    <title>PetCare - Novo animal</title>
    <style>
      body {
        font-family: "Segoe UI", sans-serif;
        margin: 0;
        min-height: 100vh;
        background:
          radial-gradient(circle at top left, rgba(15,118,110,0.14), transparent 24%),
          radial-gradient(circle at bottom right, rgba(234,88,12,0.14), transparent 26%),
          linear-gradient(135deg, #fff9f1, #f7efe4);
        color: #1f2937;
      }
      header {
        max-width: 1080px;
        margin: 34px auto 0;
        padding: 28px;
        border-radius: 30px;
        background: linear-gradient(135deg, rgba(15,118,110,0.98), rgba(17,94,89,0.95));
        color: white;
        box-shadow: 0 28px 70px rgba(15,118,110,0.2);
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 18px;
        box-sizing: border-box;
      }
      header a {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 12px 18px;
        border-radius: 999px;
        text-decoration: none;
        background: rgba(255,255,255,0.12);
        border: 1px solid rgba(255,255,255,0.18);
        color: white;
        font-size: 14px;
        font-weight: 600;
      }
      main {
        max-width: 1080px;
        margin: 22px auto 42px;
        padding: 0 18px;
      }
      .card {
        background: rgba(255, 252, 247, 0.96);
        border-radius: 28px;
        padding: 26px;
        box-shadow: 0 18px 42px rgba(120,53,15,0.08);
        border: 1px solid #eadfce;
      }
      h1 {
        margin: 0 0 8px;
        font-size: 30px;
        color: #1f2937;
      }
      header div {
        color: white;
        font-size: 30px;
        font-weight: 700;
      }
      .subhead {
        color: rgba(255,255,255,0.84);
        font-size: 15px;
        line-height: 1.7;
        max-width: 620px;
      }
      .card h2 {
        margin: 0 0 8px;
        font-size: 25px;
        color: #1f2937;
      }
      .card-copy {
        margin: 0 0 20px;
        color: #6b7280;
        font-size: 14px;
        line-height: 1.6;
      }
      label {
        display: block;
        font-size: 13px;
        color: #374151;
        font-weight: 700;
      }
      input, select {
        width: 100%;
        margin-top: 7px;
        padding: 13px 14px;
        border-radius: 16px;
        border: 1px solid #eadfce;
        font-size: 14px;
        box-sizing: border-box;
        background: #fffdf9;
        color: #1f2937;
      }
      input:focus, select:focus {
        outline: none;
        border-color: rgba(15,118,110,0.45);
        box-shadow: 0 0 0 4px rgba(15,118,110,0.08);
      }
      button {
        background: linear-gradient(135deg, #ea580c, #c2410c);
        border: none;
        color: white;
        padding: 13px 20px;
        border-radius: 999px;
        font-size: 14px;
        font-weight: 700;
        cursor: pointer;
        box-shadow: 0 16px 30px rgba(234,88,12,0.18);
      }
      .flash {
        margin-bottom: 16px;
        padding: 12px 14px;
        border-radius: 14px;
        font-size: 13px;
      }
      .flash.error {
        color: #b91c1c;
        background: rgba(220,38,38,0.08);
        border: 1px solid rgba(220,38,38,0.16);
      }
      .flash.success {
        color: #166534;
        background: rgba(22,101,52,0.08);
        border: 1px solid rgba(22,101,52,0.16);
      }
      .form-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 16px 18px;
      }
      .field-wide {
        grid-column: 1 / -1;
      }
      .actions {
        margin-top: 22px;
        display: flex;
        justify-content: flex-end;
      }
      @media (max-width: 760px) {
        header {
          margin: 18px 18px 0;
          flex-direction: column;
          align-items: flex-start;
        }
        .form-grid {
          grid-template-columns: 1fr;
        }
      }
    </style>
  </head>
  <body>
    <header>
      <a href="{{ url_for('dashboard') }}">Voltar ao painel</a>
      <div>PetCare - Novo animal</div>
    </header>
    <main>
      <section class="card">
        <h1>Registar novo animal</h1>
        {% if message %}
          <div class="flash {{ 'error' if error else 'success' }}">{{ message }}</div>
        {% endif %}
        <form method="post" action="{{ url_for('new_animal') }}" enctype="multipart/form-data">
          <div class="form-grid">
          <label>
            Nome
            <input name="name" required />
          </label>
          <label>
            Especie (ex: cao, gato)
            <input name="species" required />
          </label>
          <label>
            Raca
            <input name="breed" required />
          </label>
          <label>
            Idade (anos)
            <input name="age_years" type="number" min="0" step="0.1" required />
          </label>
          <label>
            Numero de microchip
            <input name="microchip_number" required />
          </label>
          <label>
            Estado de adocao
            <select name="adoption_status" required>
              {% for value, label in adoption_status_options %}
                <option value="{{ value }}">{{ label }}</option>
              {% endfor %}
            </select>
          </label>
          <label>
            Localizacao (tipo)
            <select name="location_type" required>
              {% for value, label in location_type_options %}
                <option value="{{ value }}">{{ label }}</option>
              {% endfor %}
            </select>
          </label>
          <label>
            Descricao da localizacao
            <input name="location_description" required />
          </label>
          <label>
            Medico responsavel
            <select name="responsible_vet" required>
              <option value="">-- Selecionar medico --</option>
              {% for vet in vets %}
                <option value="{{ vet.name }}">{{ vet.name }}</option>
              {% endfor %}
            </select>
          </label>
          <label>
            Foto do animal
            <input type="file" name="photo_file" accept="image/*" required />
          </label>
          <label>
            Documento (opcional)
            <input type="file" name="document_file" accept=".pdf,.doc,.docx,.txt,.csv,.xlsx" />
          </label>
          </div>
          <div class="actions">
            <button type="submit">Guardar animal</button>
          </div>
        </form>
      </section>
    </main>
  </body>
</html>
"""


DETAIL_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt">
  <head>
    <meta charset="UTF-8" />
    <title>PetCare - Detalhes do animal</title>
    <style>
      body {
        font-family: "Segoe UI", sans-serif;
        margin: 0;
        min-height: 100vh;
        background:
          radial-gradient(circle at top left, rgba(15,118,110,0.14), transparent 24%),
          radial-gradient(circle at bottom right, rgba(234,88,12,0.14), transparent 26%),
          linear-gradient(135deg, #fff9f1, #f7efe4);
      }
      header {
        background: linear-gradient(135deg, rgba(15,118,110,0.98), rgba(17,94,89,0.95));
        color: white;
        padding: 26px 32px;
        box-shadow: 0 28px 70px rgba(15,118,110,0.2);
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 16px;
      }
      .header-left {
        display: flex;
        flex-direction: column;
        gap: 4px;
      }
      .header-sub {
        font-size: 14px;
        color: rgba(255,255,255,0.82);
      }
      .back-button {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 12px 18px;
        border-radius: 999px;
        border: 1px solid rgba(255,255,255,0.18);
        background: rgba(255,255,255,0.12);
        box-shadow: none;
        color: white;
        font-size: 14px;
        font-weight: 700;
        text-decoration: none;
        transition: transform 0.12s ease, background 0.12s ease;
      }
      .back-button span.icon { font-size: 16px; }
      .back-button:hover { transform: translateY(-1px); background: rgba(255,255,255,0.18); }
      main { max-width: 1080px; margin: 24px auto; padding: 0 18px 36px; }
      .card { background: rgba(255, 252, 247, 0.96); border-radius: 28px; padding: 24px 26px; box-shadow: 0 18px 42px rgba(120,53,15,0.08); border: 1px solid #eadfce; margin-bottom: 24px; }
      h1 { margin: 0 0 8px; font-size: 34px; color: #1f2937; }
      .meta { font-size: 14px; color: #6b7280; margin-bottom: 10px; line-height: 1.7; }
      .tags { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 6px; }
      .tag { padding: 7px 12px; border-radius: 999px; font-size: 12px; font-weight: 700; background: #eff6ff; color: #1d4ed8; }
      .tag.red { background: #fef2f2; color: #b91c1c; }
      .tag.green { background: #ecfdf3; color: #166534; }
      h2 { margin-top: 0; font-size: 24px; color: #1f2937; }
      ul { padding-left: 18px; font-size: 14px; color: #374151; }
      .empty { font-size: 14px; color: #6b7280; line-height: 1.6; }
      a.link { color: #2563eb; text-decoration: none; word-break: break-all; }
      .photo-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin-top: 12px; }
      .photo-tile { width: 100%; aspect-ratio: 1/1; border-radius: 20px; overflow: hidden; border: 1px solid #eadfce; background: #f8faf8; box-shadow: 0 10px 30px rgba(15,23,42,0.08); cursor: pointer; display: block; }
      .photo-tile img { width: 100%; height: 100%; object-fit: contain; display: block; }
      .lightbox { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.85); z-index: 1000; align-items: center; justify-content: center; padding: 24px; }
      .lightbox.active { display: flex; }
      .lightbox img { max-width: 90vw; max-height: 90vh; object-fit: contain; border-radius: 16px; box-shadow: 0 30px 80px rgba(0,0,0,0.5); }
      .lightbox-close { position: fixed; top: 20px; right: 24px; background: rgba(255,255,255,0.15); border: 1px solid rgba(255,255,255,0.3); color: white; font-size: 24px; width: 44px; height: 44px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; font-weight: 700; }
    </style>
  </head>
  <body>
    <header>
      <div class="header-left">
        <div>PetCare - Detalhes do animal</div>
        <div class="header-sub">Consulta completa do historico e dados do animal.</div>
      </div>
      <div style="display:flex; gap:10px; align-items:center;">
        <a class="back-button" href="{{ url_for('dashboard') }}">
          <span class="icon"><</span>
          <span>Pagina principal</span>
        </a>
      </div>
    </header>

    <main>
      <section class="card">
        <h1>{{ animal.name }} ({{ format_species(animal.species) }})</h1>
        <div class="meta">
          ID: {{ animal.id }} - Criado em {{ animal.created_at }} - Atualizado em {{ animal.updated_at }}
        </div>
        {% if animal.responsible_vet %}
          <div class="meta">Medico responsavel: {{ animal.responsible_vet }}</div>
        {% endif %}
        <div class="tags">
          <span class="tag">Estado: {{ format_status(animal.adoption_status) }}</span>
          <span class="tag">Local: {{ format_location(animal.location_type) }}</span>
          {% if animal.microchip_number %}
            <span class="tag green">Microchip: {{ animal.microchip_number }}</span>
          {% else %}
            <span class="tag red">Sem microchip</span>
          {% endif %}
        </div>
        {% if animal.breed %}
          <div class="meta">Raca: {{ animal.breed }}</div>
        {% endif %}
        {% if animal.age_years is not none %}
          <div class="meta">Idade: {{ animal.age_years }} anos</div>
        {% endif %}
        {% if animal.location_description %}
          <div class="meta">Descricao local: {{ animal.location_description }}</div>
        {% endif %}
        {% if is_admin_user %}
          <div style="display:flex; gap:10px; margin-top:16px; flex-wrap:wrap;">
            <a href="{{ url_for('edit_animal_page', animal_id=animal.id) }}" style="background:#0f766e; color:white; border:none; border-radius:999px; padding:12px 18px; font-size:14px; font-weight:700; text-decoration:none;">Editar animal</a>
            <form method="post" action="{{ url_for('delete_animal_page', animal_id=animal.id) }}" onsubmit="return confirm('Tem a certeza que quer remover ' + '{{ animal.name }}' + '?')">
              <button type="submit" style="background:#b91c1c; color:white; border:none; border-radius:999px; padding:12px 18px; font-size:14px; font-weight:700; cursor:pointer;">Remover este animal</button>
            </form>
          </div>
        {% endif %}
      </section>

      <section class="card">
        <h2>Registos medicos</h2>
        {% if not animal.medical_history %}
          <div class="empty">Ainda nao existem registos medicos para este animal.</div>
        {% else %}
          <ul>
            {% for record in animal.medical_history %}
              <li>
                <strong>{{ record.date }}:</strong>
                {{ record.description }}
                {% if record.veterinarian %} - Vet: {{ record.veterinarian }}{% endif %}
              </li>
            {% endfor %}
          </ul>
        {% endif %}
      </section>

      <section class="card">
        <h2>Fotos</h2>
        {% if not animal.photo_urls %}
          <div class="empty">Nenhuma foto associada.</div>
        {% else %}
          <div class="photo-grid">
            {% for url in animal.photo_urls %}
              <div class="photo-tile" onclick="openLightbox('{{ url }}')">
                <img src="{{ url }}" alt="Foto do animal" />
              </div>
            {% endfor %}
          </div>
          <div class="lightbox" id="lightbox" onclick="closeLightbox()">
            <button class="lightbox-close" onclick="closeLightbox()">&times;</button>
            <img id="lightbox-img" src="" alt="Foto ampliada" onclick="event.stopPropagation()" />
          </div>
          <script>
            function openLightbox(url) {
              document.getElementById('lightbox-img').src = url;
              document.getElementById('lightbox').classList.add('active');
            }
            function closeLightbox() {
              document.getElementById('lightbox').classList.remove('active');
            }
            document.addEventListener('keydown', function(e) {
              if (e.key === 'Escape') closeLightbox();
            });
          </script>
        {% endif %}
      </section>

      <section class="card">
        <h2>Documentos</h2>
        {% if not animal.document_urls %}
          <div class="empty">Nenhum documento associado.</div>
        {% else %}
          <ul>
            {% for url in animal.document_urls %}
              <li><a href="{{ url }}" class="link" target="_blank" rel="noopener">{{ url.split('/')[-1] }}</a></li>
            {% endfor %}
          </ul>
        {% endif %}
        {% if is_admin_user %}
          <form method="post" action="{{ url_for('upload_document', animal_id=animal.id) }}" enctype="multipart/form-data" style="margin-top:18px; display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
            <input type="file" name="document" accept=".pdf,.doc,.docx,.txt,.csv,.xlsx" required style="font-size:14px; color:#374151;" />
            <button type="submit" style="background:#0f766e; color:white; border:none; border-radius:12px; padding:10px 18px; font-size:14px; font-weight:700; cursor:pointer;">Carregar documento</button>
          </form>
        {% endif %}
      </section>
    </main>
  </body>
</html>
"""


LOGIN_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt">
  <head>
    <meta charset="UTF-8" />
    <title>PetCare - Login</title>
    <style>
      :root {
        --bg-1: #fff8ef;
        --bg-2: #fde68a;
        --panel: rgba(255, 252, 247, 0.96);
        --ink: #1f2937;
        --muted: #6b7280;
        --line: rgba(148, 163, 184, 0.3);
        --primary: #0f766e;
        --primary-dark: #115e59;
        --accent: #f97316;
        --danger: #b91c1c;
      }
      body {
        font-family: "Segoe UI", sans-serif;
        background:
          radial-gradient(circle at top left, rgba(249,115,22,0.18), transparent 28%),
          radial-gradient(circle at bottom right, rgba(15,118,110,0.2), transparent 30%),
          linear-gradient(135deg, var(--bg-1), var(--bg-2));
        margin: 0;
        min-height: 100vh;
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 24px;
      }
      .login-shell {
        width: min(980px, 100%);
        display: grid;
        grid-template-columns: minmax(280px, 1.1fr) minmax(320px, 0.9fr);
        background: var(--panel);
        border: 1px solid rgba(255,255,255,0.45);
        border-radius: 30px;
        overflow: hidden;
        box-shadow: 0 30px 80px rgba(120,53,15,0.18);
        backdrop-filter: blur(16px);
      }
      .brand-side {
        padding: 42px;
        background: linear-gradient(165deg, rgba(15,118,110,0.96), rgba(17,94,89,0.96));
        color: white;
        position: relative;
        overflow: hidden;
      }
      .brand-side::before,
      .brand-side::after {
        content: "";
        position: absolute;
        border-radius: 999px;
        background: rgba(255,255,255,0.08);
      }
      .brand-side::before {
        width: 240px;
        height: 240px;
        top: -70px;
        right: -40px;
      }
      .brand-side::after {
        width: 180px;
        height: 180px;
        bottom: -55px;
        left: -35px;
      }
      .brand-content {
        position: relative;
        z-index: 1;
        display: flex;
        flex-direction: column;
        height: 100%;
      }
      .logo-row {
        display: flex;
        align-items: center;
        gap: 14px;
        margin-bottom: 28px;
      }
      .logo-mark {
        width: 64px;
        height: 64px;
        border-radius: 20px;
        background: rgba(255,255,255,0.14);
        border: 1px solid rgba(255,255,255,0.16);
        display: flex;
        align-items: center;
        justify-content: center;
        overflow: hidden;
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.16);
      }
      .logo-mark img {
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
      }
      .brand-name {
        margin: 0;
        font-size: 32px;
        font-weight: 800;
        letter-spacing: 0.03em;
      }
      .brand-tag {
        margin: 4px 0 0;
        font-size: 13px;
        color: rgba(255,255,255,0.76);
        text-transform: uppercase;
        letter-spacing: 0.12em;
      }
      .brand-title {
        margin: 0 0 12px;
        font-size: 38px;
        line-height: 1.05;
        max-width: 420px;
      }
      .brand-copy {
        margin: 0;
        max-width: 420px;
        color: rgba(255,255,255,0.82);
        font-size: 15px;
        line-height: 1.6;
      }
      .brand-points {
        display: grid;
        gap: 12px;
        margin-top: auto;
        padding-top: 28px;
      }
      .brand-point {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 12px 14px;
        border-radius: 16px;
        background: rgba(255,255,255,0.1);
        color: rgba(255,255,255,0.9);
        font-size: 14px;
      }
      .point-badge {
        width: 28px;
        height: 28px;
        border-radius: 999px;
        display: grid;
        place-items: center;
        background: rgba(255,255,255,0.16);
        font-weight: 700;
      }
      .form-side {
        padding: 42px;
        display: flex;
        align-items: center;
        justify-content: center;
      }
      .form-card {
        width: min(100%, 360px);
      }
      .eyebrow {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 7px 12px;
        border-radius: 999px;
        background: rgba(249,115,22,0.12);
        color: #9a3412;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        margin-bottom: 16px;
      }
      .form-card h1 {
        margin: 0 0 8px;
        color: var(--ink);
        font-size: 30px;
      }
      .form-card p {
        margin: 0 0 24px;
        color: var(--muted);
        font-size: 14px;
        line-height: 1.6;
      }
      .flash {
        margin-bottom: 16px;
        padding: 12px 14px;
        border-radius: 14px;
        font-size: 13px;
      }
      .flash.error {
        background: rgba(220,38,38,0.08);
        color: var(--danger);
        border: 1px solid rgba(220,38,38,0.16);
      }
      .flash.info {
        background: rgba(15,118,110,0.08);
        color: var(--primary-dark);
        border: 1px solid rgba(15,118,110,0.16);
      }
      form {
        display: grid;
        gap: 14px;
      }
      label {
        display: block;
        font-size: 13px;
        color: #374151;
        font-weight: 600;
      }
      input {
        width: 100%;
        margin-top: 7px;
        padding: 14px 15px;
        border-radius: 16px;
        border: 1px solid var(--line);
        background: rgba(255,255,255,0.8);
        box-sizing: border-box;
        font-size: 14px;
        color: var(--ink);
      }
      input:focus {
        outline: none;
        border-color: rgba(15,118,110,0.45);
        box-shadow: 0 0 0 4px rgba(15,118,110,0.08);
      }
      button {
        margin-top: 4px;
        padding: 14px 18px;
        border: none;
        border-radius: 16px;
        background: linear-gradient(135deg, var(--accent), #ea580c);
        color: white;
        font-size: 15px;
        font-weight: 700;
        cursor: pointer;
        box-shadow: 0 16px 30px rgba(249,115,22,0.22);
      }
      .secondary-link {
        margin-top: 12px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 100%;
        box-sizing: border-box;
        padding: 14px 18px;
        border-radius: 16px;
        border: 1px solid rgba(15,118,110,0.18);
        background: rgba(15,118,110,0.06);
        color: var(--primary-dark);
        font-size: 14px;
        font-weight: 700;
        text-decoration: none;
      }
      .credentials {
        margin-top: 18px;
        padding: 14px 16px;
        border-radius: 18px;
        background: #fffaf3;
        border: 1px solid rgba(249,115,22,0.16);
      }
      .credentials h2 {
        margin: 0 0 8px;
        font-size: 13px;
        color: #9a3412;
        text-transform: uppercase;
        letter-spacing: 0.04em;
      }
      .credentials p {
        margin: 0;
        font-size: 13px;
        color: #7c2d12;
        line-height: 1.7;
      }
      code {
        font-family: Consolas, monospace;
        font-size: 12px;
        background: rgba(15,23,42,0.06);
        padding: 2px 6px;
        border-radius: 8px;
      }
      @media (max-width: 820px) {
        .login-shell {
          grid-template-columns: 1fr;
        }
        .brand-side,
        .form-side {
          padding: 28px;
        }
        .brand-title {
          font-size: 30px;
        }
      }
    </style>
  </head>
  <body>
    <div class="login-shell">
      <section class="brand-side">
        <div class="brand-content">
          <div class="logo-row">
            <div class="logo-mark">
              <img src="{{ url_for('static', filename='petcare-logo.png') }}" alt="Logotipo PetCare" />
            </div>
            <div>
              <p class="brand-name">PetCare</p>
              <p class="brand-tag">Animal Care Platform</p>
            </div>
          </div>
          <h2 class="brand-title">Area privada para gerir animais, equipas e adocoes.</h2>
          <p class="brand-copy">
            Entra com a conta predefinida para aceder ao painel interno do projeto
            e continuar a gestao dos registos PetCare.
          </p>
          <div class="brand-points">
            <div class="brand-point">
              <div class="point-badge">24</div>
              Registo rapido de animais e respetivas fichas.
            </div>
            <div class="brand-point">
              <div class="point-badge">+</div>
              Acompanhamento de veterinarios, fotos e historico clinico.
            </div>
          </div>
        </div>
      </section>
      <section class="form-side">
        <div class="form-card">
          <div class="eyebrow">Login</div>
          <h1>Entrar na plataforma</h1>
          <p>Usa o email e a password definidos para abrir o painel principal.</p>
          {% if message %}
            <div class="flash {{ 'error' if error else 'info' }}">{{ message }}</div>
          {% endif %}
          <form method="post" action="{{ url_for('home') }}">
            <label>
              Email
              <input type="email" name="email" value="{{ default_email }}" required />
            </label>
            <label>
              Password
              <input type="password" name="password" value="{{ default_password }}" required />
            </label>
            <button type="submit">Entrar no PetCare</button>
          </form>
          <a class="secondary-link" href="{{ url_for('register_account') }}">Criar conta</a>
          <div class="credentials">
            <h2>Credenciais predefinidas</h2>
            <p>Email: <code>{{ default_email }}</code></p>
            <p>Password: <code>{{ default_password }}</code></p>
          </div>
        </div>
      </section>
    </div>
  </body>
</html>
"""


REGISTER_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt">
  <head>
    <meta charset="UTF-8" />
    <title>PetCare - Criar conta</title>
    <style>
      :root {
        --bg-1: #fff8ef;
        --bg-2: #fde68a;
        --panel: rgba(255, 252, 247, 0.96);
        --ink: #1f2937;
        --muted: #6b7280;
        --line: rgba(148, 163, 184, 0.3);
        --primary: #0f766e;
        --primary-dark: #115e59;
        --accent: #f97316;
        --danger: #b91c1c;
        --success: #166534;
      }
      body {
        font-family: "Segoe UI", sans-serif;
        background:
          radial-gradient(circle at top left, rgba(249,115,22,0.18), transparent 28%),
          radial-gradient(circle at bottom right, rgba(15,118,110,0.2), transparent 30%),
          linear-gradient(135deg, var(--bg-1), var(--bg-2));
        margin: 0;
        min-height: 100vh;
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 24px;
      }
      .shell {
        width: min(980px, 100%);
        display: grid;
        grid-template-columns: minmax(280px, 1.05fr) minmax(320px, 0.95fr);
        background: var(--panel);
        border: 1px solid rgba(255,255,255,0.45);
        border-radius: 30px;
        overflow: hidden;
        box-shadow: 0 30px 80px rgba(120,53,15,0.18);
      }
      .brand {
        padding: 42px;
        background: linear-gradient(165deg, rgba(15,118,110,0.96), rgba(17,94,89,0.96));
        color: white;
      }
      .brand h1 {
        margin: 0 0 12px;
        font-size: 36px;
      }
      .brand p {
        margin: 0;
        color: rgba(255,255,255,0.82);
        line-height: 1.7;
        font-size: 15px;
      }
      .form-side {
        padding: 42px;
        display: flex;
        align-items: center;
      }
      .form-card {
        width: min(100%, 390px);
      }
      .eyebrow {
        display: inline-flex;
        padding: 7px 12px;
        border-radius: 999px;
        background: rgba(249,115,22,0.12);
        color: #9a3412;
        font-size: 12px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 16px;
      }
      .form-card h2 {
        margin: 0 0 8px;
        color: var(--ink);
        font-size: 30px;
      }
      .form-card p {
        margin: 0 0 22px;
        color: var(--muted);
        font-size: 14px;
        line-height: 1.6;
      }
      .flash {
        margin-bottom: 16px;
        padding: 12px 14px;
        border-radius: 14px;
        font-size: 13px;
      }
      .flash.error {
        background: rgba(220,38,38,0.08);
        color: var(--danger);
        border: 1px solid rgba(220,38,38,0.16);
      }
      .flash.success {
        background: rgba(22,101,52,0.08);
        color: var(--success);
        border: 1px solid rgba(22,101,52,0.16);
      }
      form {
        display: grid;
        gap: 14px;
      }
      label {
        display: block;
        font-size: 13px;
        color: #374151;
        font-weight: 600;
      }
      input {
        width: 100%;
        margin-top: 7px;
        padding: 14px 15px;
        border-radius: 16px;
        border: 1px solid var(--line);
        background: rgba(255,255,255,0.8);
        box-sizing: border-box;
        font-size: 14px;
        color: var(--ink);
      }
      input:focus {
        outline: none;
        border-color: rgba(15,118,110,0.45);
        box-shadow: 0 0 0 4px rgba(15,118,110,0.08);
      }
      button, .back-link {
        margin-top: 4px;
        padding: 14px 18px;
        border: none;
        border-radius: 16px;
        font-size: 15px;
        font-weight: 700;
        text-decoration: none;
        text-align: center;
        box-sizing: border-box;
      }
      button {
        background: linear-gradient(135deg, var(--accent), #ea580c);
        color: white;
        cursor: pointer;
        box-shadow: 0 16px 30px rgba(249,115,22,0.22);
      }
      .back-link {
        display: inline-flex;
        justify-content: center;
        align-items: center;
        width: 100%;
        margin-top: 12px;
        background: rgba(15,118,110,0.06);
        border: 1px solid rgba(15,118,110,0.18);
        color: var(--primary-dark);
      }
      @media (max-width: 820px) {
        .shell {
          grid-template-columns: 1fr;
        }
        .brand,
        .form-side {
          padding: 28px;
        }
      }
    </style>
  </head>
  <body>
    <div class="shell">
      <section class="brand">
        <h1>Criar conta PetCare</h1>
        <p>
          Cria uma conta para entrares na plataforma. Nesta versao, o registo e
          demonstrativo e mostra apenas a confirmacao visual no ecra.
        </p>
      </section>
      <section class="form-side">
        <div class="form-card">
          <div class="eyebrow">Criar conta</div>
          <h2>Novo acesso</h2>
          <p>Preenche os dados abaixo para criar a tua conta.</p>
          {% if message %}
            <div class="flash {{ 'error' if error else 'success' }}">{{ message }}</div>
          {% endif %}
          <form method="post" action="{{ url_for('register_account') }}">
            <label>
              Nome
              <input type="text" name="name" required />
            </label>
            <label>
              Email
              <input type="email" name="email" required />
            </label>
            <label>
              Password
              <input type="password" name="password" required />
            </label>
            <label>
              Confirmar password
              <input type="password" name="confirm_password" required />
            </label>
            <button type="submit">Criar conta</button>
          </form>
          <a class="back-link" href="{{ url_for('home') }}">Voltar ao login</a>
        </div>
      </section>
    </div>
  </body>
</html>
"""


DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt">
  <head>
    <meta charset="UTF-8" />
    <title>PetCare - Painel</title>
    <style>
      :root {
        --bg: #f6efe6;
        --panel: #fffdf9;
        --ink: #1f2937;
        --muted: #6b7280;
        --line: #eadfce;
        --teal: #0f766e;
        --orange: #ea580c;
        --sand: #fff4e8;
      }
      body {
        margin: 0;
        min-height: 100vh;
        font-family: "Segoe UI", sans-serif;
        color: var(--ink);
        background:
          radial-gradient(circle at top left, rgba(15,118,110,0.12), transparent 26%),
          radial-gradient(circle at bottom right, rgba(234,88,12,0.14), transparent 24%),
          linear-gradient(135deg, #fff8ef, var(--bg));
      }
      .page {
        max-width: 1080px;
        margin: 0 auto;
        padding: 42px 20px;
      }
      .hero {
        background: linear-gradient(135deg, rgba(15,118,110,0.98), rgba(17,94,89,0.96));
        color: white;
        border-radius: 30px;
        padding: 34px;
        box-shadow: 0 28px 70px rgba(15,118,110,0.2);
      }
      .hero-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 18px;
      }
      .brand {
        display: flex;
        align-items: center;
        gap: 14px;
      }
      .brand-logo {
        width: 62px;
        height: 62px;
        border-radius: 18px;
        display: flex;
        align-items: center;
        justify-content: center;
        overflow: hidden;
        background: rgba(255,255,255,0.14);
        border: 1px solid rgba(255,255,255,0.16);
      }
      .brand-logo img {
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
      }
      .brand h1 {
        margin: 0;
        font-size: 34px;
      }
      .brand p {
        margin: 4px 0 0;
        color: rgba(255,255,255,0.8);
        font-size: 14px;
      }
      .logout {
        text-decoration: none;
        color: white;
        border: 1px solid rgba(255,255,255,0.22);
        padding: 10px 16px;
        border-radius: 999px;
        background: rgba(255,255,255,0.08);
        font-size: 14px;
      }
      .hero-copy {
        margin-top: 22px;
        max-width: 620px;
      }
      .hero-copy h2 {
        margin: 0 0 10px;
        font-size: 36px;
        line-height: 1.08;
      }
      .hero-copy p {
        margin: 0;
        color: rgba(255,255,255,0.82);
        font-size: 15px;
        line-height: 1.7;
      }
      .stats {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 14px;
        margin-top: 24px;
      }
      .stat {
        padding: 16px 18px;
        border-radius: 18px;
        background: rgba(255,255,255,0.1);
        border: 1px solid rgba(255,255,255,0.12);
      }
      .stat strong {
        display: block;
        font-size: 28px;
        margin-bottom: 4px;
      }
      .stat span {
        font-size: 13px;
        color: rgba(255,255,255,0.8);
      }
      .section-title {
        margin: 28px 0 14px;
        font-size: 15px;
        color: #7c2d12;
        text-transform: uppercase;
        letter-spacing: 0.06em;
      }
      .actions {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
        gap: 18px;
      }
      .action-card {
        background: var(--panel);
        border-radius: 24px;
        padding: 24px;
        border: 1px solid var(--line);
        box-shadow: 0 18px 42px rgba(120,53,15,0.08);
      }
      .action-badge {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 44px;
        height: 44px;
        border-radius: 14px;
        background: var(--sand);
        overflow: hidden;
        margin-bottom: 16px;
      }
      .action-badge img {
        width: 28px;
        height: 28px;
        object-fit: contain;
        display: block;
      }
      .action-card h3 {
        margin: 0 0 10px;
        font-size: 22px;
      }
      .action-card p {
        margin: 0 0 18px;
        color: var(--muted);
        font-size: 14px;
        line-height: 1.65;
      }
      .action-card a {
        display: inline-block;
        text-decoration: none;
        padding: 12px 18px;
        border-radius: 14px;
        font-size: 14px;
        font-weight: 700;
      }
      .action-card a.primary {
        background: var(--teal);
        color: white;
      }
      .action-card a.secondary {
        background: var(--orange);
        color: white;
      }
      @media (max-width: 700px) {
        .hero-top {
          flex-direction: column;
          align-items: flex-start;
        }
        .hero-copy h2 {
          font-size: 29px;
        }
      }
    </style>
  </head>
  <body>
    <main class="page">
      <section class="hero">
        <div class="hero-top">
          <div class="brand">
            <div class="brand-logo">
              <img src="{{ url_for('static', filename='petcare-logo.png') }}" alt="Logotipo PetCare" />
            </div>
            <div>
              <h1>PetCare</h1>
              <p>Painel principal da plataforma</p>
            </div>
          </div>
          <a class="logout" href="{{ url_for('logout') }}">Sair</a>
        </div>

        <div class="hero-copy">
          <h2>Escolhe o que queres gerir.</h2>
          <p>
            Depois do login, este e o menu principal para entrares rapidamente
            na lista de animais registados e na area de medicos veterinarios.
          </p>
        </div>

        <div class="stats">
          <div class="stat">
            <strong>{{ animals_count }}</strong>
            <span>Animais registados</span>
          </div>
          <div class="stat">
            <strong>{{ available_count }}</strong>
            <span>Dispon&iacute;veis para ado&ccedil;&atilde;o</span>
          </div>
          <div class="stat">
            <strong>{{ vets_count }}</strong>
            <span>Medicos veterinarios</span>
          </div>
        </div>
      </section>

      <div class="section-title">Acessos rapidos</div>
      <section class="actions">
        <article class="action-card">
          <div class="action-badge">
            <img src="{{ url_for('static', filename='dog.svg') }}" alt="Ver animais registados" />
          </div>
          <h3>Ver animais registados</h3>
          <p>
            Abre a lista completa dos animais ja registados no sistema e entra no
            detalhe de cada ficha.
          </p>
          <a class="primary" href="{{ url_for('animals_page') }}">Abrir lista de animais</a>
        </article>

        {% if is_admin_user %}
        <article class="action-card">
          <div class="action-badge">
            <img src="{{ url_for('static', filename='vet.svg') }}" alt="Medicos veterinarios" />
          </div>
          <h3>Criar m&eacute;dico veterin&aacute;rio</h3>
          <p>
            Vai para a p&aacute;gina onde podes adicionar e consultar os m&eacute;dicos
            veterin&aacute;rios configurados.
          </p>
          <a class="secondary" href="{{ url_for('vets_page') }}">Abrir m&eacute;dicos veterin&aacute;rios</a>
        </article>
        <article class="action-card">
          <div class="action-badge">
            <img src="{{ url_for('static', filename='addAnimal.svg') }}" alt="Registar animal" />
          </div>
          <h3>Registar animal</h3>
          <p>
            Abre o formulario para criar um novo animal e guardar os dados dele
            no sistema.
          </p>
          <a class="primary" href="{{ url_for('new_animal') }}">Abrir registo de animal</a>
        </article>
        {% endif %}

        <article class="action-card">
          <div class="action-badge">
            <img src="{{ url_for('static', filename='adopt.svg') }}" alt="Animais para adoção" />
          </div>
          <h3>Animais para ado&ccedil;&atilde;o</h3>
          <p>
            Mostra apenas os animais que est&atilde;o marcados como dispon&iacute;veis para
            ado&ccedil;&atilde;o no sistema.
          </p>
          <a class="secondary" href="{{ url_for('available_animals_page') }}">Ver dispon&iacute;veis para ado&ccedil;&atilde;o</a>
        </article>

        {% if is_admin_user %}
        <article class="action-card">
          <div class="action-badge" style="background:#e0f2f1;">
            <span style="font-size:24px;">📊</span>
          </div>
          <h3>Relat&oacute;rio de Ado&ccedil;&otilde;es</h3>
          <p>
            Gera o relat&oacute;rio di&aacute;rio com o estado atual dos animais registados no sistema.
          </p>
          <a class="primary" href="{{ url_for('relatorio_page') }}">Ver relat&oacute;rio</a>
        </article>
        {% endif %}
      </section>
    </main>
  </body>
</html>
"""


EDIT_ANIMAL_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt">
  <head>
    <meta charset="UTF-8" />
    <title>PetCare - Editar animal</title>
    <style>
      :root { --teal: #0f766e; --bg: #f7efe4; --line: #eadfce; --ink: #1f2937; --muted: #6b7280; }
      body { font-family: "Segoe UI", sans-serif; margin: 0; min-height: 100vh; background: radial-gradient(circle at top left, rgba(15,118,110,0.12), transparent 26%), linear-gradient(135deg, #fff8ef, var(--bg)); color: var(--ink); }
      .page { max-width: 700px; margin: 0 auto; padding: 42px 20px; }
      .back-btn { display: inline-block; margin-bottom: 24px; color: var(--teal); text-decoration: none; font-size: 14px; font-weight: 600; }
      .card { background: #fffdf9; border-radius: 24px; padding: 32px; border: 1px solid var(--line); box-shadow: 0 18px 42px rgba(120,53,15,0.08); }
      .card h2 { margin: 0 0 24px; font-size: 26px; color: var(--teal); }
      .field { margin-bottom: 18px; }
      label { display: block; font-size: 13px; font-weight: 700; color: var(--muted); margin-bottom: 6px; text-transform: uppercase; letter-spacing: 0.04em; }
      input, select { width: 100%; padding: 12px 14px; border-radius: 12px; border: 1px solid var(--line); font-size: 14px; background: #fffdf9; color: var(--ink); box-sizing: border-box; }
      input:focus, select:focus { outline: none; border-color: var(--teal); }
      .btn-save { background: var(--teal); color: white; border: none; border-radius: 14px; padding: 14px 28px; font-size: 15px; font-weight: 700; cursor: pointer; width: 100%; margin-top: 8px; }
      .error { background: #fef2f2; border: 1px solid #fca5a5; border-radius: 12px; padding: 14px; color: #b91c1c; font-size: 14px; margin-bottom: 20px; }
    </style>
  </head>
  <body>
    <main class="page">
      <a class="back-btn" href="{{ url_for('animal_detail', animal_id=animal.id) }}">&larr; Voltar ao detalhe</a>
      <div class="card">
        <h2>Editar — {{ animal.name }}</h2>
        {% if error %}<div class="error">{{ error }}</div>{% endif %}
        <form method="post">
          <div class="field"><label>Nome</label><input name="name" value="{{ animal.name }}" required /></div>
          <div class="field"><label>Esp&eacute;cie</label><input name="species" value="{{ animal.species }}" required /></div>
          <div class="field"><label>Ra&ccedil;a</label><input name="breed" value="{{ animal.breed or '' }}" /></div>
          <div class="field"><label>Idade (anos)</label><input name="age_years" type="number" step="0.1" min="0" value="{{ animal.age_years if animal.age_years is not none else '' }}" /></div>
          <div class="field"><label>N&uacute;mero de microchip</label><input name="microchip_number" value="{{ animal.microchip_number or '' }}" /></div>
          <div class="field">
            <label>Estado de ado&ccedil;&atilde;o</label>
            <select name="adoption_status">
              {% for val, label in adoption_status_options %}
                <option value="{{ val }}" {% if animal.adoption_status.value == val %}selected{% endif %}>{{ label }}</option>
              {% endfor %}
            </select>
          </div>
          <div class="field">
            <label>Tipo de localiza&ccedil;&atilde;o</label>
            <select name="location_type">
              {% for val, label in location_type_options %}
                <option value="{{ val }}" {% if animal.location_type.value == val %}selected{% endif %}>{{ label }}</option>
              {% endfor %}
            </select>
          </div>
          <div class="field"><label>Descri&ccedil;&atilde;o do local</label><input name="location_description" value="{{ animal.location_description or '' }}" /></div>
          <div class="field"><label>M&eacute;dico veterin&aacute;rio respons&aacute;vel</label><input name="responsible_vet" value="{{ animal.responsible_vet or '' }}" /></div>
          <button class="btn-save" type="submit">Guardar altera&ccedil;&otilde;es</button>
        </form>

        <div style="margin-top:28px; border-top:1px solid var(--line); padding-top:24px;">
          <h3 style="margin:0 0 14px; font-size:17px; color:var(--ink);">Documentos</h3>
          {% if animal.document_urls %}
            <ul style="padding-left:18px; margin:0 0 14px; font-size:14px; color:#374151;">
              {% for url in animal.document_urls %}
                <li><a href="{{ url }}" target="_blank" rel="noopener" style="color:#0f766e;">{{ url.split('/')[-1] }}</a></li>
              {% endfor %}
            </ul>
          {% else %}
            <p style="font-size:14px; color:var(--muted); margin:0 0 14px;">Nenhum documento associado.</p>
          {% endif %}
          <form method="post" action="{{ url_for('upload_document', animal_id=animal.id) }}" enctype="multipart/form-data" style="display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
            <input type="file" name="document" accept=".pdf,.doc,.docx,.txt,.csv,.xlsx" required style="font-size:14px; color:#374151;" />
            <button type="submit" style="background:#0f766e; color:white; border:none; border-radius:12px; padding:10px 18px; font-size:14px; font-weight:700; cursor:pointer;">Carregar documento</button>
          </form>
        </div>
      </div>
    </main>
  </body>
</html>
"""


RELATORIO_TEMPLATE = """
<!DOCTYPE html>
<html lang="pt">
  <head>
    <meta charset="UTF-8" />
    <title>PetCare - Relat&oacute;rio de Ado&ccedil;&otilde;es</title>
    <style>
      :root {
        --bg: #f6efe6;
        --panel: #fffdf9;
        --ink: #1f2937;
        --muted: #6b7280;
        --line: #eadfce;
        --teal: #0f766e;
      }
      body {
        margin: 0;
        min-height: 100vh;
        font-family: "Segoe UI", sans-serif;
        color: var(--ink);
        background:
          radial-gradient(circle at top left, rgba(15,118,110,0.12), transparent 26%),
          linear-gradient(135deg, #fff8ef, var(--bg));
      }
      .page { max-width: 780px; margin: 0 auto; padding: 42px 20px; }
      .back-btn {
        display: inline-block;
        margin-bottom: 24px;
        color: var(--teal);
        text-decoration: none;
        font-size: 14px;
        font-weight: 600;
      }
      .card {
        background: var(--panel);
        border-radius: 24px;
        padding: 32px;
        border: 1px solid var(--line);
        box-shadow: 0 18px 42px rgba(120,53,15,0.08);
      }
      .card h2 { margin: 0 0 8px; font-size: 26px; color: var(--teal); }
      .card .date { color: var(--muted); font-size: 13px; margin-bottom: 24px; }
      .stats-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
        gap: 12px;
        margin-bottom: 28px;
      }
      .stat-box {
        background: #f0fdf9;
        border: 1px solid #99f6e4;
        border-radius: 16px;
        padding: 16px;
        text-align: center;
      }
      .stat-box strong { display: block; font-size: 32px; color: var(--teal); }
      .stat-box span { font-size: 12px; color: var(--muted); }
      .animal-list { list-style: none; padding: 0; margin: 0; }
      .animal-list li {
        padding: 10px 14px;
        border-radius: 10px;
        background: #f0fdf9;
        border: 1px solid #99f6e4;
        margin-bottom: 8px;
        font-size: 14px;
      }
      .error-box {
        background: #fff1f2;
        border: 1px solid #fca5a5;
        border-radius: 16px;
        padding: 20px;
        color: #b91c1c;
        font-size: 14px;
      }
    </style>
  </head>
  <body>
    <main class="page">
      <a class="back-btn" href="{{ url_for('dashboard') }}">&larr; Voltar ao painel</a>
      <div class="card">
        {% if error %}
          <div class="error-box">{{ error }}</div>
        {% else %}
          <h2>Relat&oacute;rio Di&aacute;rio de Ado&ccedil;&otilde;es</h2>
          <p class="date">{{ data }}</p>
          <div class="stats-grid">
            <div class="stat-box"><strong>{{ total }}</strong><span>Total</span></div>
            <div class="stat-box"><strong>{{ disponiveis }}</strong><span>Dispon&iacute;veis</span></div>
            <div class="stat-box"><strong>{{ em_tratamento }}</strong><span>Em tratamento</span></div>
            <div class="stat-box"><strong>{{ adotados }}</strong><span>Adotados</span></div>
            <div class="stat-box"><strong>{{ reservados }}</strong><span>Reservados</span></div>
          </div>
          {% if animais_disponiveis %}
          <h3 style="font-size:15px; margin-bottom:10px;">Animais dispon&iacute;veis para ado&ccedil;&atilde;o</h3>
          <ul class="animal-list">
            {% for a in animais_disponiveis %}
            <li>{{ a }}</li>
            {% endfor %}
          </ul>
          {% endif %}
        {% endif %}
      </div>
    </main>
  </body>
</html>
"""


def create_app() -> Flask:
    app = Flask(__name__)
    load_config(app)
    app.secret_key = app.config["SECRET_KEY"]

    # Blueprints da API JSON
    app.register_blueprint(animals_bp, url_prefix="/api/animals")

    repo = get_animal_repository(
        filepath=app.config["ANIMALS_FILE"],
        repository_type=app.config["ANIMAL_REPOSITORY_PROVIDER"],
        cosmos_url=app.config["COSMOSDB_URL"],
        cosmos_key=app.config["COSMOSDB_KEY"],
        cosmos_database=app.config["COSMOSDB_DATABASE"],
        cosmos_container=app.config["COSMOSDB_CONTAINER_ANIMALS"],
    )
    user_repo = get_user_repository(
        app.config["USERS_FILE"],
        repository_type=app.config["ANIMAL_REPOSITORY_PROVIDER"],
        cosmos_url=app.config["COSMOSDB_URL"],
        cosmos_key=app.config["COSMOSDB_KEY"],
        cosmos_database=app.config["COSMOSDB_DATABASE"],
        cosmos_container=app.config["COSMOSDB_CONTAINER_USERS"],
    )
    vet_repo = get_vet_repository(
        app.config["VETS_FILE"],
        repository_type=app.config["ANIMAL_REPOSITORY_PROVIDER"],
        cosmos_url=app.config["COSMOSDB_URL"],
        cosmos_key=app.config["COSMOSDB_KEY"],
        cosmos_database=app.config["COSMOSDB_DATABASE"],
        cosmos_container=app.config["COSMOSDB_CONTAINER_VETS"],
    )
    photo_storage = get_photo_storage_service(
        provider=app.config["PHOTO_STORAGE_PROVIDER"],
        upload_dir=app.config["LOCAL_PHOTOS_DIR"],
        url_prefix=app.config["LOCAL_PHOTOS_URL_PREFIX"],
        blob_account_url=app.config.get("BLOB_ACCOUNT_URL"),
        blob_container=app.config.get("BLOB_CONTAINER_PHOTOS", "animal-photos"),
        blob_connection_string=app.config.get("BLOB_CONNECTION_STRING"),
    )

    app.extensions["animal_repository"] = repo
    app.extensions["user_repository"] = user_repo
    app.extensions["vet_repository"] = vet_repo
    app.extensions["photo_storage_service"] = photo_storage

    adoption_status_labels = {
        AdoptionStatus.AVAILABLE.value: "Dispon\u00edvel para ado\u00e7\u00e3o",
        AdoptionStatus.IN_TREATMENT.value: "Em tratamento",
        AdoptionStatus.ADOPTED.value: "Adotado",
        AdoptionStatus.RESERVED.value: "Reservado",
    }
    location_type_labels = {
        LocationType.ADOPTION_CENTER.value: "Centro de ado\u00e7\u00e3o",
        LocationType.TEMPORARY_HOME.value: "Fam\u00edlia de acolhimento tempor\u00e1rio",
        LocationType.VET_CLINIC.value: "Cl\u00ednica veterin\u00e1ria",
    }

    def format_status(value) -> str:
        raw_value = getattr(value, "value", value)
        return adoption_status_labels.get(raw_value, str(raw_value))

    def format_location(value) -> str:
        raw_value = getattr(value, "value", value)
        return location_type_labels.get(raw_value, str(raw_value))

    def format_species(value: str) -> str:
        normalized = (value or "").strip().lower()
        species_map = {
            "cao": "C\u00e3o",
            "cão": "C\u00e3o",
            "dog": "C\u00e3o",
            "gato": "Gato",
            "cat": "Gato",
        }
        return species_map.get(normalized, value.title() if value else "")

    def format_datetime_pt(value) -> str:
        if isinstance(value, str):
            try:
                value = datetime.fromisoformat(value)
            except ValueError:
                return value
        if not isinstance(value, datetime):
            return str(value)
        return value.strftime("%d/%m/%Y as %H:%M")

    @app.context_processor
    def inject_template_helpers():
        return {
            "format_status": format_status,
            "format_location": format_location,
            "format_species": format_species,
            "format_datetime_pt": format_datetime_pt,
            "is_admin_user": is_admin(),
            "current_user_role": session.get("user_role", "user"),
        }

    @app.route("/", methods=["GET", "POST"])
    def home():
        if request.method == "GET" and session.get("authenticated"):
            return redirect(url_for("dashboard"))

        message = "Credenciais demo prontas a usar."
        error = False

        if request.method == "POST":
            email = (request.form.get("email") or "").strip()
            password = request.form.get("password") or ""

            if not email or not password:
                message = "Indica email e password."
                error = True
            else:
                registered_user = user_repo.get_user_by_email(email)

                if registered_user and check_password_hash(
                    registered_user.password_hash, password
                ):
                    session["authenticated"] = True
                    session["user_email"] = registered_user.email
                    session["user_role"] = registered_user.role
                    session.permanent = True
                    return redirect(url_for("dashboard"))

                if email == DEFAULT_LOGIN_EMAIL and password == DEFAULT_LOGIN_PASSWORD:
                    session["authenticated"] = True
                    session["user_email"] = DEFAULT_LOGIN_EMAIL
                    session["user_role"] = "admin"
                    session.permanent = True
                    return redirect(url_for("dashboard"))

                message = "Email ou password incorretos."
                error = True

        return render_template_string(
            LOGIN_TEMPLATE,
            message=message,
            error=error,
            default_email=DEFAULT_LOGIN_EMAIL,
            default_password=DEFAULT_LOGIN_PASSWORD,
        )

    @app.get("/logout")
    @login_required
    def logout():
        session.clear()
        return redirect(url_for("home"))

    @app.route("/register", methods=["GET", "POST"])
    def register_account():
        message = None
        error = False

        if request.method == "POST":
            name = (request.form.get("name") or "").strip()
            email = (request.form.get("email") or "").strip()
            password = request.form.get("password") or ""
            confirm_password = request.form.get("confirm_password") or ""

            if not name or not email or not password or not confirm_password:
                message = "Preenche todos os campos."
                error = True
            elif password != confirm_password:
                message = "As passwords nao coincidem."
                error = True
            elif len(password) < 8:
                message = "A password deve ter pelo menos 8 caracteres."
                error = True
            else:
                try:
                    user_repo.create_user(
                        UserCreate(
                            name=name,
                            email=email,
                            password_hash=generate_password_hash(password),
                        )
                    )
                    message = (
                        f"Conta criada com sucesso para {name}. Agora podes voltar ao login."
                    )
                except (ValidationError, ValueError) as exc:
                    message = str(exc)
                    error = True

        return render_template_string(
            REGISTER_TEMPLATE,
            message=message,
            error=error,
        )

    @app.get("/dashboard")
    @login_required
    def dashboard():
        animals = repo.list_animals()
        vets = vet_repo.list_vets()
        available_animals = [
            a for a in animals if getattr(a, "adoption_status", None) == AdoptionStatus.AVAILABLE
        ]
        return render_template_string(
            DASHBOARD_TEMPLATE,
            animals_count=len(animals),
            available_count=len(available_animals),
            vets_count=len(vets),
        )

    @app.get("/relatorio")
    @admin_required
    def relatorio_page():
        func_url = app.config.get("FUNCTION_RELATORIO_URL")
        func_key = app.config.get("FUNCTION_RELATORIO_KEY")
        if not func_url or not func_key:
            return render_template_string(
                RELATORIO_TEMPLATE,
                error="Relatório não configurado (FUNCTION_RELATORIO_URL ou FUNCTION_RELATORIO_KEY em falta).",
            )
        try:
            url = f"{func_url}?code={func_key}"
            with urllib.request.urlopen(url, timeout=10) as resp:
                texto = resp.read().decode("utf-8")
        except Exception as exc:
            return render_template_string(RELATORIO_TEMPLATE, error=f"Erro ao obter relatório: {exc}")

        linhas = texto.splitlines()
        data = ""
        total = disponiveis = em_tratamento = adotados = reservados = 0
        animais_disponiveis = []
        em_lista = False
        for linha in linhas:
            if linha.startswith("Data:"):
                data = linha.replace("Data:", "").strip()
            elif "Total de animais" in linha:
                total = int(linha.split(":")[-1].strip())
            elif "Disponiveis para adocao" in linha:
                disponiveis = int(linha.split(":")[-1].strip())
            elif "Em tratamento" in linha:
                em_tratamento = int(linha.split(":")[-1].strip())
            elif "Adotados" in linha:
                adotados = int(linha.split(":")[-1].strip())
            elif "Reservados" in linha:
                reservados = int(linha.split(":")[-1].strip())
            elif "Animais disponiveis" in linha:
                em_lista = True
            elif em_lista and linha.startswith("  -"):
                animais_disponiveis.append(linha.strip("- ").strip())
            elif linha.startswith("="):
                em_lista = False

        return render_template_string(
            RELATORIO_TEMPLATE,
            data=data,
            total=total,
            disponiveis=disponiveis,
            em_tratamento=em_tratamento,
            adotados=adotados,
            reservados=reservados,
            animais_disponiveis=animais_disponiveis,
            error=None,
        )

    @app.get("/animals")
    @login_required
    def animals_page():
        animals = repo.list_animals()

        adoption_status_options = [
            (AdoptionStatus.AVAILABLE.value, "Disponivel"),
            (AdoptionStatus.IN_TREATMENT.value, "Em tratamento"),
            (AdoptionStatus.ADOPTED.value, "Adotado"),
            (AdoptionStatus.RESERVED.value, "Reservado"),
        ]

        location_type_options = [
            (LocationType.ADOPTION_CENTER.value, "Centro de adocao"),
            (LocationType.TEMPORARY_HOME.value, "Casa temporaria"),
            (LocationType.VET_CLINIC.value, "Clinica veterinaria"),
        ]

        return render_template_string(
            ANIMALS_TEMPLATE,
            animals=animals,
            adoption_status_options=adoption_status_options,
            location_type_options=location_type_options,
        )

    @app.get("/animals/available")
    @login_required
    def available_animals_page():
        animals = [
            animal
            for animal in repo.list_animals()
            if getattr(animal, "adoption_status", None) == AdoptionStatus.AVAILABLE
        ]
        return render_template_string(AVAILABLE_ANIMALS_TEMPLATE, animals=animals)

    @app.route("/animals/new", methods=["GET", "POST"])
    @admin_required
    def new_animal():
        message = None
        error = False

        if request.method == "POST":
            try:
                photo_file = request.files.get("photo_file")
                if not photo_file or not photo_file.filename:
                    raise ValueError("A foto do animal e obrigatoria.")

                age_raw = (request.form.get("age_years") or "").strip()
                data = AnimalCreate(
                    name=request.form.get("name", ""),
                    species=request.form.get("species", ""),
                    breed=request.form.get("breed"),
                    age_years=float(age_raw) if age_raw else None,
                    microchip_number=request.form.get("microchip_number"),
                    adoption_status=AdoptionStatus(
                        request.form.get("adoption_status")
                        or AdoptionStatus.AVAILABLE.value
                    ),
                    location_type=LocationType(request.form.get("location_type", "")),
                    location_description=request.form.get("location_description"),
                    responsible_vet=request.form.get("responsible_vet"),
                )
                animal = repo.create_animal(data)
                photo_url = photo_storage.save_animal_photo(animal.id, photo_file)
                repo.add_photo_url(animal.id, photo_url)
                doc_file = request.files.get("document_file")
                if doc_file and doc_file.filename:
                    try:
                        doc_url = photo_storage.save_animal_document(animal.id, doc_file)
                        repo.add_document_url(animal.id, doc_url)
                    except ValueError:
                        pass
                return redirect(url_for("animals_page"))
            except (ValidationError, ValueError) as exc:
                message = f"Erro ao criar animal: {exc}"
                error = True

        adoption_status_options = [
            (AdoptionStatus.AVAILABLE.value, "Disponivel"),
            (AdoptionStatus.IN_TREATMENT.value, "Em tratamento"),
            (AdoptionStatus.ADOPTED.value, "Adotado"),
            (AdoptionStatus.RESERVED.value, "Reservado"),
        ]

        location_type_options = [
            (LocationType.ADOPTION_CENTER.value, "Centro de adocao"),
            (LocationType.TEMPORARY_HOME.value, "Casa temporaria"),
            (LocationType.VET_CLINIC.value, "Clinica veterinaria"),
        ]

        return render_template_string(
            NEW_ANIMAL_TEMPLATE,
            message=message,
            error=error,
            adoption_status_options=adoption_status_options,
            location_type_options=location_type_options,
            vets=vet_repo.list_vets(),
        )

    @app.route("/vets", methods=["GET", "POST"])
    @admin_required
    def vets_page():
        message = None
        error = False

        if request.method == "POST":
            try:
                vet_repo.create_vet(
                    VeterinarianCreate(
                        name=request.form.get("name", ""),
                        birth_date=request.form.get("birth_date"),
                        license_no=request.form.get("license_no"),
                        specialty=request.form.get("specialty"),
                        phone=request.form.get("phone"),
                        email=request.form.get("email"),
                    )
                )
                return redirect(url_for("vets_page"))
            except (ValidationError, ValueError) as exc:
                message = str(exc)
                error = True

        vets = vet_repo.list_vets()
        return render_template_string(
            """
<!DOCTYPE html>
<html lang="pt">
  <head>
    <meta charset="UTF-8" />
    <title>PetCare - Medicos veterinarios</title>
    <style>
      body {
        font-family: "Segoe UI", sans-serif;
        margin: 0;
        padding: 34px 0 42px;
        color: #1f2937;
        background:
          radial-gradient(circle at top left, rgba(15,118,110,0.14), transparent 24%),
          radial-gradient(circle at bottom right, rgba(234,88,12,0.14), transparent 26%),
          linear-gradient(135deg, #fff9f1, #f7efe4);
      }
      main {
        max-width: 1080px;
        margin: 0 auto;
        padding: 0 18px;
      }
      .card {
        background: rgba(255, 252, 247, 0.96);
        border-radius: 28px;
        padding: 26px;
        box-shadow: 0 18px 42px rgba(120,53,15,0.08);
        border: 1px solid #eadfce;
        margin-bottom: 20px;
      }
      h1 {
        margin: 0 0 8px;
        font-size: 30px;
        color: #1f2937;
      }
      h2 {
        margin: 0 0 8px;
        font-size: 24px;
        color: #1f2937;
      }
      .copy {
        margin: 0 0 20px;
        color: #6b7280;
        font-size: 14px;
        line-height: 1.6;
      }
      label {
        display: block;
        font-size: 13px;
        color: #374151;
        font-weight: 700;
      }
      input {
        width: 100%;
        margin-top: 7px;
        padding: 13px 14px;
        border-radius: 16px;
        border: 1px solid #eadfce;
        font-size: 14px;
        box-sizing: border-box;
        background: #fffdf9;
        color: #1f2937;
      }
      input:focus {
        outline: none;
        border-color: rgba(15,118,110,0.45);
        box-shadow: 0 0 0 4px rgba(15,118,110,0.08);
      }
      button {
        background: linear-gradient(135deg, #ea580c, #c2410c);
        border: none;
        color: white;
        padding: 13px 20px;
        border-radius: 999px;
        font-size: 14px;
        font-weight: 700;
        cursor: pointer;
        box-shadow: 0 16px 30px rgba(234,88,12,0.18);
      }
      .flash {
        margin-bottom: 16px;
        padding: 12px 14px;
        border-radius: 14px;
        font-size: 13px;
      }
      .flash.error {
        color: #b91c1c;
        background: rgba(220,38,38,0.08);
        border: 1px solid rgba(220,38,38,0.16);
      }
      .flash.success {
        color: #166534;
        background: rgba(22,101,52,0.08);
        border: 1px solid rgba(22,101,52,0.16);
      }
      ul {
        margin: 0;
        padding-left: 0;
        font-size: 14px;
        list-style: none;
      }
      li {
        padding: 16px 18px;
        border-radius: 18px;
        background: #fffdf9;
        border: 1px solid #eadfce;
        margin-bottom: 12px;
        line-height: 1.7;
      }
      a.nav {
        color: #0f766e;
        text-decoration: none;
        font-size: 14px;
        font-weight: 700;
        display: inline-block;
        margin-bottom: 16px;
      }
      .form-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 16px 18px;
      }
      .actions {
        margin-top: 22px;
        display: flex;
        justify-content: flex-end;
      }
      @media (max-width: 760px) {
        .form-grid {
          grid-template-columns: 1fr;
        }
      }
    </style>
  </head>
  <body>
    <main>
      <a class="nav" href="{{ url_for('home') }}">Voltar a pagina inicial</a>
      <section class="card">
        <h1>Medicos veterinarios</h1>
        {% if message %}
          <div class="flash {{ "error" if error else "success" }}">{{ message }}</div>
        {% endif %}
        <form method="post" action="{{ url_for('vets_page') }}">
          <div class="form-grid">
          <label>
            Nome do medico
            <input name="name" placeholder="Ex.: Dra. Ana Silva" />
          </label>
          <label>
            Data de nascimento
            <input name="birth_date" type="date" />
          </label>
          <label>
            Numero de cedula profissional
            <input name="license_no" placeholder="Ex.: OMV 12345" />
          </label>
          <label>
            Especialidade
            <input name="specialty" placeholder="Ex.: Cirurgia, Dermatologia..." />
          </label>
          <label>
            Contacto (telemovel)
            <input name="phone" placeholder="Ex.: 912 345 678" />
          </label>
          <label>
            Email
            <input name="email" placeholder="Ex.: vet@exemplo.pt" />
          </label>
          <button type="submit">Adicionar medico</button>
        </form>
      </section>
      <section class="card">
        <h2>Lista de medicos configurados</h2>
        {% if not vets %}
          <p>Ainda nao existem medicos registados.</p>
        {% else %}
          <ul>
            {% for vet in vets %}
              <li>
                <strong>{{ vet.name }}</strong>
                {% if vet.specialty %} - Especialidade: {{ vet.specialty }}{% endif %}
                {% if vet.license_no %} - Cedula profissional: {{ vet.license_no }}{% endif %}
                {% if vet.birth_date %} - Data de nascimento: {{ vet.birth_date }}{% endif %}
                {% if vet.phone %} - Telefone: {{ vet.phone }}{% endif %}
                {% if vet.email %} - Email: {{ vet.email }}{% endif %}
                <form method="post" action="{{ url_for('delete_vet_page', vet_id=vet.id) }}" style="margin-top:12px;">
                  <button type="submit" style="background:#b91c1c; color:white; border:none; border-radius:999px; padding:10px 16px; font-size:13px; font-weight:700; cursor:pointer;">Remover medico veterinario</button>
                </form>
              </li>
            {% endfor %}
          </ul>
        {% endif %}
      </section>
    </main>
  </body>
</html>
            """,
            message=message,
            error=error,
            vets=vets,
        )

    @app.post("/animals/<animal_id>/delete")
    @admin_required
    def delete_animal_page(animal_id: str):
        repo.delete_animal(animal_id)
        return redirect(url_for("animals_page"))

    @app.post("/vets/<vet_id>/delete")
    @admin_required
    def delete_vet_page(vet_id: str):
        vet_repo.delete_vet(vet_id)
        return redirect(url_for("vets_page"))

    @app.route("/animals/<animal_id>/edit", methods=["GET", "POST"])
    @admin_required
    def edit_animal_page(animal_id: str):
        animal = repo.get_animal(animal_id)
        if not animal:
            return {"error": "Animal nao encontrado"}, 404

        adoption_status_options = [
            (AdoptionStatus.AVAILABLE.value, "Disponível para adoção"),
            (AdoptionStatus.IN_TREATMENT.value, "Em tratamento"),
            (AdoptionStatus.ADOPTED.value, "Adotado"),
            (AdoptionStatus.RESERVED.value, "Reservado"),
        ]
        location_type_options = [
            (LocationType.ADOPTION_CENTER.value, "Centro de adoção"),
            (LocationType.TEMPORARY_HOME.value, "Família de acolhimento temporário"),
            (LocationType.VET_CLINIC.value, "Clínica veterinária"),
        ]

        if request.method == "POST":
            try:
                age_raw = request.form.get("age_years", "").strip()
                data = AnimalUpdate(
                    name=request.form.get("name"),
                    species=request.form.get("species"),
                    breed=request.form.get("breed") or None,
                    age_years=float(age_raw) if age_raw else None,
                    microchip_number=request.form.get("microchip_number") or None,
                    adoption_status=request.form.get("adoption_status"),
                    location_type=request.form.get("location_type"),
                    location_description=request.form.get("location_description") or None,
                    responsible_vet=request.form.get("responsible_vet") or None,
                )
                repo.update_animal(animal_id, data)
                return redirect(url_for("animal_detail", animal_id=animal_id))
            except (ValidationError, ValueError) as exc:
                return render_template_string(
                    EDIT_ANIMAL_TEMPLATE,
                    animal=animal,
                    adoption_status_options=adoption_status_options,
                    location_type_options=location_type_options,
                    error=str(exc),
                )

        return render_template_string(
            EDIT_ANIMAL_TEMPLATE,
            animal=animal,
            adoption_status_options=adoption_status_options,
            location_type_options=location_type_options,
            error=None,
        )

    @app.get("/animals/<animal_id>")
    @login_required
    def animal_detail(animal_id: str):
        animal = repo.get_animal(animal_id)
        if not animal:
            return {"error": "Animal nao encontrado"}, 404
        return render_template_string(DETAIL_TEMPLATE, animal=animal)

    @app.post("/animals/<animal_id>/upload-document")
    @admin_required
    def upload_document(animal_id: str):
        doc_file = request.files.get("document")
        if not doc_file or not doc_file.filename:
            return redirect(url_for("animal_detail", animal_id=animal_id))
        try:
            doc_url = photo_storage.save_animal_document(animal_id, doc_file)
            repo.add_document_url(animal_id, doc_url)
        except ValueError:
            pass
        return redirect(url_for("animal_detail", animal_id=animal_id))

    @app.get("/health")
    def health_check():
        return {"status": "ok"}, 200

    @app.errorhandler(403)
    def forbidden(_error):
        return (
            render_template_string(
                """
<!DOCTYPE html>
<html lang="pt">
  <head>
    <meta charset="UTF-8" />
    <title>Acesso proibido</title>
    <style>
      body { font-family: "Segoe UI", sans-serif; background: #f7efe4; color: #1f2937; margin: 0; display: grid; place-items: center; min-height: 100vh; }
      .card { background: #fffdf9; border: 1px solid #eadfce; border-radius: 24px; padding: 32px; width: min(560px, 92vw); box-shadow: 0 18px 42px rgba(120,53,15,0.08); }
      a { color: #0f766e; font-weight: 700; text-decoration: none; }
    </style>
  </head>
  <body>
    <div class="card">
      <h1>Acesso reservado</h1>
      <p>Esta acao esta disponivel apenas para administradores.</p>
      <p><a href="{{ url_for('dashboard') }}">Voltar ao painel principal</a></p>
    </div>
  </body>
</html>
                """
            ),
            403,
        )

    return app

