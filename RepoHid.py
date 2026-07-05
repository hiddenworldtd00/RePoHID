#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔═══════════════════════════════════════════════════════════════════════════════╗
║                                                                               ║
║   ██████╗ ███████╗██████╗  ██████╗ ██╗  ██╗██╗██████╗                        ║
║   ██╔══██╗██╔════╝██╔══██╗██╔═══██╗██║  ██║██║██╔══██╗                       ║
║   ██████╔╝█████╗  ██████╔╝██║   ██║███████║██║██║  ██║                       ║
║   ██╔══██╗██╔══╝  ██╔═══╝ ██║   ██║██╔══██║██║██║  ██║                       ║
║   ██║  ██║███████╗██║     ╚██████╔╝██║  ██║██║██████╔╝                       ║
║   ╚═╝  ╚═╝╚══════╝╚═╝      ╚═════╝ ╚═╝  ╚═╝╚═╝╚═════╝                        ║
║                                                                               ║
║   Website Reporter & Analyzer                                                 ║
║   Développé par HiddenWorld - Informaticien Tchadien                          ║
║   Version: 1.0.0                                                              ║
╚═══════════════════════════════════════════════════════════════════════════════╝
"""

import sys
import os
import re
import json
import time
import urllib.request
import urllib.parse
import urllib.error
import ssl
from html.parser import HTMLParser
from datetime import datetime
from urllib.robotparser import RobotFileParser

# ═══════════════════════════════════════════════════════════════════════════════
# COULEURS TERMINAL
# ═══════════════════════════════════════════════════════════════════════════════
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    MAGENTA = '\033[95m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    END = '\033[0m'

def green(text): return f"{Colors.GREEN}{text}{Colors.END}"
def yellow(text): return f"{Colors.YELLOW}{text}{Colors.END}"
def red(text): return f"{Colors.RED}{text}{Colors.END}"
def blue(text): return f"{Colors.BLUE}{text}{Colors.END}"
def cyan(text): return f"{Colors.CYAN}{text}{Colors.END}"
def magenta(text): return f"{Colors.MAGENTA}{text}{Colors.END}"
def bold(text): return f"{Colors.BOLD}{text}{Colors.END}"
def dim(text): return f"{Colors.DIM}{text}{Colors.END}"

# ═══════════════════════════════════════════════════════════════════════════════
# BARRE DE PROGRESSION
# ═══════════════════════════════════════════════════════════════════════════════
def show_progress(operation_name, duration=2.0):
    """Affiche une barre de progression de 1% à 100% en vert."""
    print(f"\n{cyan('[OPERATION]')} {bold(operation_name)}")
    print(f"{blue('─' * 60)}")
    
    for i in range(1, 101):
        filled = int(i / 2)
        bar = f"{'█' * filled}{'░' * (50 - filled)}"
        percent = f"{i:3d}%"
        sys.stdout.write(f"\r{Colors.GREEN}[{bar}] {percent}{Colors.END}")
        sys.stdout.flush()
        time.sleep(duration / 100)
    
    print()
    print(f"{blue('─' * 60)}")

def show_result(message, success=True):
    """Affiche le résultat en jaune."""
    status = f"{Colors.GREEN}[✓ SUCCESS]{Colors.END}" if success else f"{Colors.RED}[✗ FAILED]{Colors.END}"
    print(f"{status} {Colors.YELLOW}{message}{Colors.END}\n")

def show_info(message):
    print(f"{Colors.BLUE}[INFO]{Colors.END} {message}")

def show_error(message):
    print(f"{Colors.RED}[ERROR]{Colors.END} {message}")

def show_warning(message):
    print(f"{Colors.YELLOW}[WARNING]{Colors.END} {message}")

def show_detail(label, value):
    print(f"  {Colors.CYAN}{label}:{Colors.END} {Colors.YELLOW}{value}{Colors.END}")

# ═══════════════════════════════════════════════════════════════════════════════
# PARSER HTML
# ═══════════════════════════════════════════════════════════════════════════════
class LinkParser(HTMLParser):
    def __init__(self, base_url):
        super().__init__()
        self.base_url = base_url
        self.links = []
        self.resources = []
        self.forms = []
        self.meta_tags = {}
        self.title = ""
        self.in_title = False
        self.current_form = None
        
    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        
        # Titre
        if tag == 'title':
            self.in_title = True
            
        # Liens et ressources
        if tag == 'a' and 'href' in attrs_dict:
            href = self._resolve_url(attrs_dict['href'])
            self.links.append({'url': href, 'text': '', 'type': 'link'})
            
        elif tag in ['link', 'script', 'img', 'video', 'audio', 'source']:
            src_attr = 'href' if tag == 'link' else 'src'
            if src_attr in attrs_dict:
                url = self._resolve_url(attrs_dict[src_attr])
                self.resources.append({
                    'url': url,
                    'type': tag,
                    'attributes': attrs_dict
                })
                
        # Formulaires
        elif tag == 'form':
            self.current_form = {
                'action': attrs_dict.get('action', ''),
                'method': attrs_dict.get('method', 'GET').upper(),
                'inputs': []
            }
        elif tag in ['input', 'textarea', 'select'] and self.current_form:
            self.current_form['inputs'].append({
                'type': attrs_dict.get('type', 'text'),
                'name': attrs_dict.get('name', ''),
                'id': attrs_dict.get('id', ''),
                'required': 'required' in attrs_dict or 'required' in [a[0] for a in attrs]
            })
            
        # Meta tags
        elif tag == 'meta':
            name = attrs_dict.get('name', attrs_dict.get('property', ''))
            content = attrs_dict.get('content', '')
            if name and content:
                self.meta_tags[name] = content
                
    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False
        elif tag == 'form' and self.current_form:
            self.forms.append(self.current_form)
            self.current_form = None
            
    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif self.links and not self.links[-1]['text']:
            self.links[-1]['text'] = data.strip()
            
    def _resolve_url(self, url):
        if url.startswith(('http://', 'https://', '//')):
            return url
        return urllib.parse.urljoin(self.base_url, url)

# ═══════════════════════════════════════════════════════════════════════════════
# ANALYSEUR DE SITE WEB
# ═══════════════════════════════════════════════════════════════════════════════
class WebsiteAnalyzer:
    def __init__(self, base_url, max_depth=2):
        self.base_url = base_url.rstrip('/')
        self.domain = urllib.parse.urlparse(base_url).netloc
        self.max_depth = max_depth
        self.visited = set()
        self.pages = {}
        self.resources = []
        self.external_links = []
        self.forms = []
        self.apis = []
        self.headers = {}
        self.cookies = []
        self.technologies = []
        self.errors = []
        self.ssl_info = {}
        
    def _create_context(self):
        """Crée un contexte SSL qui accepte les certificats auto-signés."""
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx
        
    def _fetch_url(self, url, timeout=15):
        """Récupère le contenu d'une URL."""
        try:
            req = urllib.request.Request(
                url,
                headers={
                    'User-Agent': 'RepoHid/1.0 (Website Analyzer by HiddenWorld)',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'fr,en;q=0.5',
                    'Accept-Encoding': 'identity',
                    'Connection': 'keep-alive',
                }
            )
            
            ctx = self._create_context()
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as response:
                content = response.read().decode('utf-8', errors='ignore')
                headers = dict(response.headers)
                return {
                    'success': True,
                    'content': content,
                    'status': response.getcode(),
                    'headers': headers,
                    'url': response.geturl()
                }
        except urllib.error.HTTPError as e:
            return {'success': False, 'error': f"HTTP {e.code}: {e.reason}", 'status': e.code}
        except urllib.error.URLError as e:
            return {'success': False, 'error': str(e.reason), 'status': 0}
        except Exception as e:
            return {'success': False, 'error': str(e), 'status': 0}
            
    def _is_same_domain(self, url):
        """Vérifie si l'URL appartient au même domaine."""
        parsed = urllib.parse.urlparse(url)
        return parsed.netloc == self.domain or not parsed.netloc
        
    def _is_resource(self, url):
        """Vérifie si l'URL est une ressource statique."""
        ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
        resource_exts = ['.css', '.js', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.ico', 
                        '.woff', '.woff2', '.ttf', '.eot', '.mp4', '.webm', '.mp3', '.pdf',
                        '.json', '.xml', '.zip', '.tar', '.gz']
        return ext in resource_exts
        
    def _detect_technologies(self, headers, content):
        """Détecte les technologies utilisées."""
        techs = []
        
        # Serveur
        server = headers.get('Server', '')
        if server:
            techs.append(f"Serveur: {server}")
            
        # Frameworks/CMS
        if 'wp-content' in content or 'wordpress' in content.lower():
            techs.append("CMS: WordPress")
        if 'drupal' in content.lower():
            techs.append("CMS: Drupal")
        if 'joomla' in content.lower():
            techs.append("CMS: Joomla")
        if 'react' in content.lower() or 'reactjs' in content.lower():
            techs.append("Framework: React")
        if 'vue' in content.lower() or 'vuejs' in content.lower():
            techs.append("Framework: Vue.js")
        if 'angular' in content.lower():
            techs.append("Framework: Angular")
        if 'jquery' in content.lower():
            techs.append("Library: jQuery")
        if 'bootstrap' in content.lower():
            techs.append("Framework: Bootstrap")
        if 'laravel' in content.lower():
            techs.append("Framework: Laravel")
        if 'django' in content.lower():
            techs.append("Framework: Django")
        if 'next.js' in content.lower() or 'nextjs' in content.lower():
            techs.append("Framework: Next.js")
            
        # Headers
        powered = headers.get('X-Powered-By', '')
        if powered:
            techs.append(f"Powered-By: {powered}")
            
        return techs
        
    def _analyze_page(self, url, depth=0):
        """Analyse une page et ses liens."""
        if url in self.visited or depth > self.max_depth:
            return
            
        self.visited.add(url)
        show_progress(f"Analyse de {url[:50]}...", duration=1.5)
        
        result = self._fetch_url(url)
        
        if not result['success']:
            self.errors.append({'url': url, 'error': result.get('error', 'Unknown')})
            show_result(f"Échec: {url[:50]}... - {result.get('error', '')}", success=False)
            return
            
        content = result['content']
        headers = result['headers']
        
        # Parser le HTML
        parser = LinkParser(url)
        try:
            parser.feed(content)
        except Exception:
            pass
            
        # Stocker les informations de la page
        self.pages[url] = {
            'title': parser.title,
            'meta': parser.meta_tags,
            'status': result['status'],
            'size': len(content),
            'depth': depth
        }
        
        # Stocker les ressources
        for res in parser.resources:
            if res not in self.resources:
                self.resources.append(res)
                
        # Stocker les formulaires
        for form in parser.forms:
            form['page'] = url
            self.forms.append(form)
            
        # Stocker les headers
        self.headers[url] = headers
        
        # Détecter les technologies
        techs = self._detect_technologies(headers, content)
        for tech in techs:
            if tech not in self.technologies:
                self.technologies.append(tech)
                
        # Analyser les liens
        for link in parser.links:
            link_url = link['url']
            
            if self._is_resource(link_url):
                continue
                
            if self._is_same_domain(link_url):
                if link_url not in self.visited:
                    self._analyze_page(link_url, depth + 1)
            else:
                if link_url not in [l['url'] for l in self.external_links]:
                    self.external_links.append(link)
                    
        # Détecter les APIs potentielles
        api_patterns = ['/api/', '/graphql', '/rest/', '/v1/', '/v2/', '/swagger', '/openapi']
        for pattern in api_patterns:
            if pattern in content.lower():
                self.apis.append({'pattern': pattern, 'page': url})
                
        show_result(f"Page analysée: {url[:60]}...")
        
    def analyze(self):
        """Lance l'analyse complète du site."""
        print(f"\n{cyan('═' * 79)}")
        print(f"{cyan('║')} {bold('DÉBUT DE L\'ANALYSE')} {' ' * 58}{cyan('║')}")
        print(f"{cyan('═' * 79)}\n")
        
        show_info(f"Cible: {bold(self.base_url)}")
        show_info(f"Profondeur: {self.max_depth}")
        show_info(f"Domaine: {self.domain}")
        
        # Analyser la page principale
        self._analyze_page(self.base_url, 0)
        
        # Récupérer les cookies
        try:
            ctx = self._create_context()
            req = urllib.request.Request(self.base_url, headers={'User-Agent': 'RepoHid/1.0'})
            with urllib.request.urlopen(req, context=ctx) as response:
                cookies = response.headers.get_all('Set-Cookie') if hasattr(response.headers, 'get_all') else []
                if not cookies and 'Set-Cookie' in response.headers:
                    cookies = [response.headers['Set-Cookie']]
                self.cookies = cookies
        except Exception:
            pass
            
        print(f"\n{cyan('═' * 79)}")
        print(f"{cyan('║')} {bold('ANALYSE TERMINÉE')} {' ' * 60}{cyan('║')}")
        print(f"{cyan('═' * 79)}\n")
        
        return len(self.pages) > 0

# ═══════════════════════════════════════════════════════════════════════════════
# GÉNÉRATEUR DE RAPPORTS
# ═══════════════════════════════════════════════════════════════════════════════
class ReportGenerator:
    def __init__(self, analyzer, output_dir='reports'):
        self.analyzer = analyzer
        self.output_dir = output_dir
        self.user_details = {}
        self.timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        self.report_name = f"repohid_report_{analyzer.domain.replace('.', '_')}_{self.timestamp}"
        
    def _ensure_dir(self):
        """Crée le dossier de sortie s'il n'existe pas."""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            
    def generate_html(self):
        """Génère un rapport HTML complet."""
        show_progress("Génération du rapport HTML", duration=2.0)
        
        self._ensure_dir()
        filepath = os.path.join(self.output_dir, f"{self.report_name}.html")
        
        html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>RepoHid Report - {self.analyzer.domain}</title>
    <style>
        :root {{
            --primary: #00d4aa;
            --secondary: #ff6b6b;
            --accent: #ffd93d;
            --dark: #1a1a2e;
            --darker: #16213e;
            --light: #e94560;
            --text: #eee;
            --text-dim: #aaa;
        }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: var(--dark);
            color: var(--text);
            line-height: 1.6;
        }}
        .header {{
            background: linear-gradient(135deg, var(--darker) 0%, var(--dark) 100%);
            padding: 40px 20px;
            text-align: center;
            border-bottom: 3px solid var(--primary);
        }}
        .header h1 {{
            font-size: 3em;
            color: var(--primary);
            text-shadow: 0 0 20px rgba(0,212,170,0.3);
            margin-bottom: 10px;
        }}
        .header .subtitle {{
            color: var(--text-dim);
            font-size: 1.2em;
        }}
        .header .author {{
            color: var(--accent);
            margin-top: 15px;
            font-style: italic;
        }}
        .container {{
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }}
        .section {{
            background: var(--darker);
            border-radius: 10px;
            padding: 25px;
            margin-bottom: 20px;
            border-left: 4px solid var(--primary);
        }}
        .section h2 {{
            color: var(--primary);
            margin-bottom: 15px;
            font-size: 1.5em;
        }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }}
        .stat-card {{
            background: rgba(0,212,170,0.1);
            border: 1px solid var(--primary);
            border-radius: 8px;
            padding: 20px;
            text-align: center;
        }}
        .stat-card .number {{
            font-size: 2.5em;
            font-weight: bold;
            color: var(--primary);
        }}
        .stat-card .label {{
            color: var(--text-dim);
            margin-top: 5px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }}
        th, td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }}
        th {{
            background: rgba(0,212,170,0.2);
            color: var(--primary);
            font-weight: 600;
        }}
        tr:hover {{ background: rgba(255,255,255,0.05); }}
        .badge {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            margin: 2px;
        }}
        .badge-primary {{ background: var(--primary); color: var(--dark); }}
        .badge-secondary {{ background: var(--secondary); color: white; }}
        .badge-accent {{ background: var(--accent); color: var(--dark); }}
        .resource-tag {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 4px;
            font-size: 0.8em;
            margin: 2px;
            background: rgba(233,69,96,0.2);
            color: var(--light);
        }}
        .url-link {{
            color: var(--primary);
            text-decoration: none;
            word-break: break-all;
        }}
        .url-link:hover {{ text-decoration: underline; }}
        .footer {{
            text-align: center;
            padding: 30px;
            color: var(--text-dim);
            border-top: 1px solid rgba(255,255,255,0.1);
            margin-top: 40px;
        }}
        .footer .hiddenworld {{
            color: var(--primary);
            font-weight: bold;
        }}
        .progress-bar {{
            width: 100%;
            height: 30px;
            background: var(--darker);
            border-radius: 15px;
            overflow: hidden;
            margin: 20px 0;
            border: 1px solid var(--primary);
        }}
        .progress-fill {{
            height: 100%;
            background: linear-gradient(90deg, var(--primary), #00ff88);
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--dark);
            font-weight: bold;
            transition: width 0.3s ease;
        }}
        .details-box {{
            background: rgba(255,217,61,0.1);
            border: 1px solid var(--accent);
            border-radius: 8px;
            padding: 20px;
            margin: 15px 0;
        }}
        .details-box h3 {{
            color: var(--accent);
            margin-bottom: 10px;
        }}
        .tech-list {{
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
        }}
        .tech-item {{
            background: rgba(0,212,170,0.15);
            border: 1px solid var(--primary);
            padding: 8px 16px;
            border-radius: 20px;
            font-size: 0.9em;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>🌐 RepoHid</h1>
        <div class="subtitle">Website Reporter & Analyzer</div>
        <div class="author">Développé par HiddenWorld - Informaticien Tchadien</div>
        <div style="margin-top: 10px; color: var(--text-dim);">Généré le {datetime.now().strftime('%d/%m/%Y à %H:%M:%S')}</div>
    </div>
    
    <div class="container">
        <!-- Résumé -->
        <div class="section">
            <h2>📊 Résumé Exécutif</h2>
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="number">{len(self.analyzer.pages)}</div>
                    <div class="label">Pages Découvertes</div>
                </div>
                <div class="stat-card">
                    <div class="number">{len(self.analyzer.resources)}</div>
                    <div class="label">Ressources</div>
                </div>
                <div class="stat-card">
                    <div class="number">{len(self.analyzer.external_links)}</div>
                    <div class="label">Liens Externes</div>
                </div>
                <div class="stat-card">
                    <div class="number">{len(self.analyzer.forms)}</div>
                    <div class="label">Formulaires</div>
                </div>
                <div class="stat-card">
                    <div class="number">{len(self.analyzer.apis)}</div>
                    <div class="label">APIs Potentielles</div>
                </div>
                <div class="stat-card">
                    <div class="number">{len(self.analyzer.technologies)}</div>
                    <div class="label">Technologies</div>
                </div>
            </div>
        </div>
"""
        
        # Détails utilisateur
        if self.user_details:
            html += f"""
        <div class="section">
            <h2>📝 Détails du Rapport</h2>
            <div class="details-box">
                <h3>Informations saisies par l'utilisateur</h3>
"""
            for key, value in self.user_details.items():
                if value:
                    label = key.replace('_', ' ').title()
                    html += f"                <p><strong>{label}:</strong> {value}</p>\n"
            html += """            </div>
        </div>
"""
        
        # Technologies
        if self.analyzer.technologies:
            html += f"""
        <div class="section">
            <h2>🛠️ Technologies Détectées</h2>
            <div class="tech-list">
"""
            for tech in self.analyzer.technologies:
                html += f"                <div class=\"tech-item\">{tech}</div>\n"
            html += """            </div>
        </div>
"""
        
        # Pages
        html += f"""
        <div class="section">
            <h2>📄 Pages Découvertes ({len(self.analyzer.pages)})</h2>
            <table>
                <tr>
                    <th>URL</th>
                    <th>Titre</th>
                    <th>Status</th>
                    <th>Taille</th>
                </tr>
"""
        for url, info in self.analyzer.pages.items():
            html += f"""                <tr>
                    <td><a href="{url}" class="url-link" target="_blank">{url[:80]}{'...' if len(url) > 80 else ''}</a></td>
                    <td>{info.get('title', 'N/A')[:50]}</td>
                    <td><span class="badge badge-primary">{info.get('status', 'N/A')}</span></td>
                    <td>{info.get('size', 0):,} bytes</td>
                </tr>
"""
        html += """            </table>
        </div>
"""
        
        # Ressources
        if self.analyzer.resources:
            html += f"""
        <div class="section">
            <h2>📦 Ressources Trouvées ({len(self.analyzer.resources)})</h2>
            <table>
                <tr>
                    <th>Type</th>
                    <th>URL</th>
                </tr>
"""
            for res in self.analyzer.resources[:100]:
                html += f"""                <tr>
                    <td><span class="resource-tag">{res['type']}</span></td>
                    <td><a href="{res['url']}" class="url-link" target="_blank">{res['url'][:100]}{'...' if len(res['url']) > 100 else ''}</a></td>
                </tr>
"""
            if len(self.analyzer.resources) > 100:
                html += f"""                <tr><td colspan="2" style="text-align:center;color:var(--text-dim)">... et {len(self.analyzer.resources) - 100} ressources supplémentaires</td></tr>
"""
            html += """            </table>
        </div>
"""
        
        # Liens externes
        if self.analyzer.external_links:
            html += f"""
        <div class="section">
            <h2>🔗 Liens Externes ({len(self.analyzer.external_links)})</h2>
            <table>
                <tr>
                    <th>URL</th>
                    <th>Texte</th>
                </tr>
"""
            for link in self.analyzer.external_links[:50]:
                html += f"""                <tr>
                    <td><a href="{link['url']}" class="url-link" target="_blank">{link['url'][:100]}{'...' if len(link['url']) > 100 else ''}</a></td>
                    <td>{link.get('text', 'N/A')[:50]}</td>
                </tr>
"""
            if len(self.analyzer.external_links) > 50:
                html += f"""                <tr><td colspan="2" style="text-align:center;color:var(--text-dim)">... et {len(self.analyzer.external_links) - 50} liens supplémentaires</td></tr>
"""
            html += """            </table>
        </div>
"""
        
        # Formulaires
        if self.analyzer.forms:
            html += f"""
        <div class="section">
            <h2>📝 Formulaires ({len(self.analyzer.forms)})</h2>
"""
            for i, form in enumerate(self.analyzer.forms, 1):
                html += f"""            <div style="margin: 15px 0; padding: 15px; background: rgba(255,255,255,0.05); border-radius: 8px;">
                <p><strong>Formulaire #{i}</strong> sur <a href="{form['page']}" class="url-link">{form['page'][:60]}</a></p>
                <p>Action: {form.get('action', 'N/A')} | Méthode: <span class="badge badge-secondary">{form.get('method', 'GET')}</span></p>
                <table style="margin-top: 10px;">
                    <tr><th>Champ</th><th>Type</th><th>Requis</th></tr>
"""
                for inp in form.get('inputs', []):
                    required = '<span class="badge badge-secondary">Oui</span>' if inp.get('required') else '<span class="badge badge-accent">Non</span>'
                    html += f"""                    <tr><td>{inp.get('name', 'N/A')}</td><td>{inp.get('type', 'text')}</td><td>{required}</td></tr>
"""
                html += """                </table>
            </div>
"""
            html += """        </div>
"""
        
        # Headers
        if self.analyzer.headers:
            html += f"""
        <div class="section">
            <h2>📡 Headers HTTP</h2>
"""
            for url, headers in list(self.analyzer.headers.items())[:5]:
                html += f"""            <div style="margin: 15px 0;">
                <p><strong>{url[:80]}</strong></p>
                <table>
                    <tr><th>Header</th><th>Valeur</th></tr>
"""
                for key, value in headers.items():
                    html += f"""                    <tr><td>{key}</td><td>{str(value)[:200]}</td></tr>
"""
                html += """                </table>
            </div>
"""
            html += """        </div>
"""
        
        # Cookies
        if self.analyzer.cookies:
            html += f"""
        <div class="section">
            <h2>🍪 Cookies ({len(self.analyzer.cookies)})</h2>
            <table>
                <tr><th>Cookie</th></tr>
"""
            for cookie in self.analyzer.cookies:
                html += f"""                <tr><td>{cookie}</td></tr>
"""
            html += """            </table>
        </div>
"""
        
        # Erreurs
        if self.analyzer.errors:
            html += f"""
        <div class="section">
            <h2>⚠️ Erreurs Rencontrées ({len(self.analyzer.errors)})</h2>
            <table>
                <tr><th>URL</th><th>Erreur</th></tr>
"""
            for error in self.analyzer.errors:
                html += f"""                <tr>
                    <td><a href="{error['url']}" class="url-link">{error['url'][:80]}</a></td>
                    <td><span class="badge badge-secondary">{error['error']}</span></td>
                </tr>
"""
            html += """            </table>
        </div>
"""
        
        html += f"""
        <div class="footer">
            <p>📊 Rapport généré par <span class="hiddenworld">RepoHid</span> - HiddenWorld</p>
            <p>Informaticien Tchadien | {datetime.now().strftime('%Y')}</p>
            <p style="margin-top: 10px; font-size: 0.9em;">Ce rapport est confidentiel et destiné à un usage professionnel.</p>
        </div>
    </div>
</body>
</html>"""
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)
            
        show_result(f"Rapport HTML généré: {filepath}")
        return filepath
        
    def generate_json(self):
        """Génère un rapport JSON."""
        show_progress("Génération du rapport JSON", duration=1.5)
        
        self._ensure_dir()
        filepath = os.path.join(self.output_dir, f"{self.report_name}.json")
        
        report = {
            'tool': 'RepoHid',
            'version': '1.0.0',
            'author': 'HiddenWorld - Informaticien Tchadien',
            'generated_at': datetime.now().isoformat(),
            'target': self.analyzer.base_url,
            'user_details': self.user_details,
            'summary': {
                'pages_found': len(self.analyzer.pages),
                'resources_found': len(self.analyzer.resources),
                'external_links': len(self.analyzer.external_links),
                'forms_found': len(self.analyzer.forms),
                'apis_found': len(self.analyzer.apis),
                'technologies': len(self.analyzer.technologies),
                'errors': len(self.analyzer.errors)
            },
            'pages': self.analyzer.pages,
            'resources': self.analyzer.resources,
            'external_links': self.analyzer.external_links,
            'forms': self.analyzer.forms,
            'apis': self.analyzer.apis,
            'technologies': self.analyzer.technologies,
            'headers': self.analyzer.headers,
            'cookies': self.analyzer.cookies,
            'errors': self.analyzer.errors
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
            
        show_result(f"Rapport JSON généré: {filepath}")
        return filepath
        
    def generate_txt(self):
        """Génère un rapport texte."""
        show_progress("Génération du rapport TXT", duration=1.5)
        
        self._ensure_dir()
        filepath = os.path.join(self.output_dir, f"{self.report_name}.txt")
        
        lines = [
            "=" * 80,
            " " * 25 + "REPOHID - WEBSITE REPORTER",
            " " * 20 + "Développé par HiddenWorld",
            " " * 15 + "Informaticien Tchadien",
            "=" * 80,
            f"\nGénéré le: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}",
            f"Cible: {self.analyzer.base_url}",
            f"Domaine: {self.analyzer.domain}",
            "\n" + "-" * 80,
            "RÉSUMÉ",
            "-" * 80,
            f"Pages découvertes: {len(self.analyzer.pages)}",
            f"Ressources trouvées: {len(self.analyzer.resources)}",
            f"Liens externes: {len(self.analyzer.external_links)}",
            f"Formulaires: {len(self.analyzer.forms)}",
            f"APIs potentielles: {len(self.analyzer.apis)}",
            f"Technologies: {len(self.analyzer.technologies)}",
            f"Erreurs: {len(self.analyzer.errors)}",
        ]
        
        if self.user_details:
            lines.extend([
                "\n" + "-" * 80,
                "DÉTAILS UTILISATEUR",
                "-" * 80
            ])
            for key, value in self.user_details.items():
                if value:
                    lines.append(f"{key.replace('_', ' ').title()}: {value}")
        
        if self.analyzer.technologies:
            lines.extend([
                "\n" + "-" * 80,
                "TECHNOLOGIES DÉTECTÉES",
                "-" * 80
            ])
            for tech in self.analyzer.technologies:
                lines.append(f"  • {tech}")
        
        lines.extend([
            "\n" + "-" * 80,
            f"PAGES DÉCOUVERTES ({len(self.analyzer.pages)})",
            "-" * 80
        ])
        for url, info in self.analyzer.pages.items():
            lines.append(f"\n  URL: {url}")
            lines.append(f"  Titre: {info.get('title', 'N/A')}")
            lines.append(f"  Status: {info.get('status', 'N/A')}")
            lines.append(f"  Taille: {info.get('size', 0):,} bytes")
        
        if self.analyzer.resources:
            lines.extend([
                "\n" + "-" * 80,
                f"RESSOURCES ({len(self.analyzer.resources)})",
                "-" * 80
            ])
            for res in self.analyzer.resources:
                lines.append(f"  [{res['type']}] {res['url']}")
        
        if self.analyzer.external_links:
            lines.extend([
                "\n" + "-" * 80,
                f"LIENS EXTERNES ({len(self.analyzer.external_links)})",
                "-" * 80
            ])
            for link in self.analyzer.external_links:
                lines.append(f"  {link['url']}")
        
        if self.analyzer.forms:
            lines.extend([
                "\n" + "-" * 80,
                f"FORMULAIRES ({len(self.analyzer.forms)})",
                "-" * 80
            ])
            for i, form in enumerate(self.analyzer.forms, 1):
                lines.append(f"\n  Formulaire #{i}")
                lines.append(f"  Page: {form['page']}")
                lines.append(f"  Action: {form.get('action', 'N/A')}")
                lines.append(f"  Méthode: {form.get('method', 'GET')}")
                for inp in form.get('inputs', []):
                    lines.append(f"    - {inp.get('name', 'N/A')} ({inp.get('type', 'text')}) {'[Requis]' if inp.get('required') else ''}")
        
        if self.analyzer.errors:
            lines.extend([
                "\n" + "-" * 80,
                f"ERREURS ({len(self.analyzer.errors)})",
                "-" * 80
            ])
            for error in self.analyzer.errors:
                lines.append(f"  {error['url']}: {error['error']}")
        
        lines.extend([
            "\n" + "=" * 80,
            "Fin du rapport - RepoHid by HiddenWorld",
            "=" * 80
        ])
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
            
        show_result(f"Rapport TXT généré: {filepath}")
        return filepath
        
    def generate_all(self, formats=None):
        """Génère tous les rapports demandés."""
        if formats is None:
            formats = ['html']
            
        paths = {}
        
        if 'html' in formats:
            paths['html'] = self.generate_html()
        if 'json' in formats:
            paths['json'] = self.generate_json()
        if 'txt' in formats:
            paths['txt'] = self.generate_txt()
            
        return paths

# ═══════════════════════════════════════════════════════════════════════════════
# INTERFACE PRINCIPALE
# ═══════════════════════════════════════════════════════════════════════════════
def print_banner():
    """Affiche la bannière RepoHid."""
    banner = f"""
{cyan('╔═══════════════════════════════════════════════════════════════════════════════╗')}
{cyan('║')}                                                                               {cyan('║')}
{cyan('║')}   {green('██████╗ ███████╗██████╗  ██████╗ ██╗  ██╗██╗██████╗ ')}                       {cyan('║')}
{cyan('║')}   {green('██╔══██╗██╔════╝██╔══██╗██╔═══██╗██║  ██║██║██╔══██╗')}                       {cyan('║')}
{cyan('║')}   {green('██████╔╝█████╗  ██████╔╝██║   ██║███████║██║██║  ██║')}                       {cyan('║')}
{cyan('║')}   {green('██╔══██╗██╔══╝  ██╔═══╝ ██║   ██║██╔══██║██║██║  ██║')}                       {cyan('║')}
{cyan('║')}   {green('██║  ██║███████╗██║     ╚██████╔╝██║  ██║██║██████╔╝')}                       {cyan('║')}
{cyan('║')}   {green('╚═╝  ╚═╝╚══════╝╚═╝      ╚═════╝ ╚═╝  ╚═╝╚═╝╚═════╝ ')}                       {cyan('║')}
{cyan('║')}                                                                               {cyan('║')}
{cyan('║')}   {yellow('Website Reporter & Analyzer - HiddenWorld')}                                  {cyan('║')}
{cyan('║')}   {blue('Version: 1.0.0  |  Informaticien Tchadien')}                                  {cyan('║')}
{cyan('╚═══════════════════════════════════════════════════════════════════════════════╝')}
"""
    print(banner)

def get_user_details():
    """Demande les détails supplémentaires à l'utilisateur."""
    print(f"\n{cyan('┌─────────────────────────────────────────────────────────────────────────────┐')}")
    print(f"{cyan('│')} {bold('DÉTAILS SUPPLÉMENTAIRES DU RAPPORT')}                                         {cyan('│')}")
    print(f"{cyan('└─────────────────────────────────────────────────────────────────────────────┘')}\n")
    
    print(f"{dim('(Appuyez sur Entrée pour ignorer une question')}\n")
    
    details = {}
    details['auteur'] = input(f"{yellow('Votre nom / Auteur du rapport: ')}{Colors.END}").strip()
    details['objectif'] = input(f"{yellow('Objectif de l\'analyse: ')}{Colors.END}").strip()
    details['notes'] = input(f"{yellow('Notes / Commentaires: ')}{Colors.END}").strip()
    details['priorite'] = input(f"{yellow('Priorité (Basse/Moyenne/Haute/Critique): ')}{Colors.END}").strip() or "Moyenne"
    details['tags'] = input(f"{yellow('Tags (séparés par virgule): ')}{Colors.END}").strip()
    
    return details

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='RepoHid - Website Reporter & Analyzer')
    parser.add_argument('url', nargs='?', help='URL du site web à analyser')
    parser.add_argument('-o', '--output', default='reports', help='Dossier de sortie')
    parser.add_argument('-d', '--depth', type=int, default=2, help='Profondeur de crawl (1-5)')
    parser.add_argument('--no-details', action='store_true', help='Ne pas demander de détails')
    parser.add_argument('--json', action='store_true', help='Exporter aussi en JSON')
    parser.add_argument('--txt', action='store_true', help='Exporter aussi en TXT')
    
    args = parser.parse_args()
    
    print_banner()
    
    # Demander l'URL si non fournie
    if not args.url:
        args.url = input(f"\n{yellow('Entrez l\'URL du site web: ')}{Colors.END}").strip()
    
    if not args.url:
        show_error("Aucune URL fournie. Arrêt.")
        sys.exit(1)
    
    # Normaliser l'URL
    if not args.url.startswith(('http://', 'https://')):
        args.url = 'https://' + args.url
    
    show_info(f"Cible: {bold(args.url)}")
    show_info(f"Profondeur: {args.depth}")
    show_info(f"Dossier de sortie: {args.output}")
    
    # Détails supplémentaires
    details = {}
    if not args.no_details:
        details = get_user_details()
    
    # Analyser le site
    analyzer = WebsiteAnalyzer(args.url, max_depth=args.depth)
    
    if not analyzer.analyze():
        show_error("L'analyse a échoué. Vérifiez l'URL et votre connexion.")
        sys.exit(1)
    
    # Générer le rapport
    report_gen = ReportGenerator(analyzer, args.output)
    report_gen.user_details = details
    
    # Générer tous les rapports demandés
    formats = ['html']
    if args.json:
        formats.append('json')
    if args.txt:
        formats.append('txt')
    
    report_paths = report_gen.generate_all(formats)
    
    # Résumé final
    print(f"\n{cyan('╔═══════════════════════════════════════════════════════════════════════════════╗')}")
    print(f"{cyan('║')} {bold(green('RAPPORT GÉNÉRÉ AVEC SUCCÈS !'))}                                               {cyan('║')}")
    print(f"{cyan('╚═══════════════════════════════════════════════════════════════════════════════╝')}\n")
    
    show_detail("Site analysé", analyzer.base_url)
    show_detail("Pages découvertes", str(len(analyzer.pages)))
    show_detail("Ressources trouvées", str(len(analyzer.resources)))
    show_detail("Liens externes", str(len(analyzer.external_links)))
    show_detail("Formulaires trouvés", str(len(analyzer.forms)))
    show_detail("APIs découvertes", str(len(analyzer.apis)))
    
    print(f"\n{cyan('Fichiers de rapport:')}")
    for fmt, path in report_paths.items():
        print(f"  {green('[✓]')} {yellow(path)}")
    
    print(f"\n{green('Merci d\'utiliser RepoHid - HiddenWorld, Informaticien Tchadien')}\n")

if __name__ == "__main__":
    main()
