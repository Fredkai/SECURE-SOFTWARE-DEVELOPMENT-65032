"""Local teaching server. Keep it on loopback and use synthetic accounts only."""
from getpass import getpass
from html import escape
from http.cookies import SimpleCookie, CookieError
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs
from portal import Portal

USERS = ("alice", "ben", "jo")
STYLE = Path(__file__).with_name('portal.css').read_text(encoding="utf-8-sig")

def login_form():
    return """<h1>Course registration</h1><p>Sign in to your campus account.</p>
    <form method="post" action="/login">
    <label>Account<select name="name"><option value="alice">Alice · Student</option>
    <option value="ben">Ben · Student</option><option value="jo">Jo · Registrar</option></select></label>
    <label>Lab passphrase<input name="password" type="password" required maxlength="128"
    autocomplete="current-password"></label><button>Sign in</button></form>"""

def dashboard(service, token):
    name, role, catalog = service.home(token)
    code_list = "".join(f"<li>{escape(code)}</li>" for code in catalog)
    result = f"""<form class="exit" method="post" action="/logout"><button>Sign out</button></form>
    <h1>{escape(name.title())}</h1><p>{escape(role.title())} account</p>
    <section><h2>Course catalog</h2><ul>{code_list}</ul>"""
    if role == "student":
        options = "".join(f"<option>{escape(code)}</option>" for code in catalog)
        result += f"""<form method="post" action="/enroll"><label>Choose a course
        <select name="code">{options}</select></label><button>Enroll me</button></form>"""
    else:
        result += """<form method="post" action="/publish"><label>New course code
        <input name="code" placeholder="SE303" pattern="[A-Z]{2}[0-9]{3}" required maxlength="5"></label>
        <button>Publish course</button></form>"""
    return result+"""</section><section><h2>Schedule lookup</h2>
    <p>Students may view their own schedule. Registrars may view either student.</p>
    <form method="post" action="/read"><label>Student<select name="owner"><option value="alice">Alice</option>
    <option value="ben">Ben</option></select></label><button>View schedule</button></form></section>"""

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, fmt, *args):
        # No request targets, credentials or form fields in console logs.
        pass

    def send_error(self, code, message=None, explain=None):
        self.page(code,"Request rejected.")

    def page(self, status, content, cookie=None):
        html = f"""<!doctype html><html lang="en"><meta charset="utf-8">
        <meta name="viewport" content="width=device-width,initial-scale=1">
        <title>Campus | Registration</title><link rel="stylesheet" href="/portal.css">
        <main><header>CAMPUS &nbsp; / &nbsp; REGISTRATION LAB</header>{content}
        <footer>Synthetic accounts only &nbsp; · &nbsp; Local demonstration</footer></main></html>"""
        css = getattr(self,'path','')=='/portal.css' and status==200
        data = (STYLE if css else html).encode()
        self.send_response(status)
        self.send_header("Content-Type", ("text/css" if css else "text/html")+"; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        if cookie is not None:
            self.send_header("Set-Cookie",f"sid={cookie}; HttpOnly; SameSite=Strict; Path=/; Max-Age={900 if cookie else 0}")
        self.end_headers()
        self.wfile.write(data)

    def handle_app(self, post):
        host = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host")!=host or (post and self.headers.get("Origin")!="http://"+host):
            return self.page(403,"Request rejected.")
        app = self.server.portal
        try:
            jar = SimpleCookie(self.headers.get("Cookie",""))
            token = jar["sid"].value if "sid" in jar else ""
            if not post:
                if self.path=="/portal.css":
                    return self.page(200,"")
                if self.path!="/":
                    return self.page(404,"Page unavailable.")
                return self.page(200,dashboard(app,token) if token else login_form())
            size=int(self.headers.get("Content-Length","0"))
            if not 0<=size<=2048 or self.headers.get_content_type()!="application/x-www-form-urlencoded":
                return self.page(400,"Invalid request.")
            fields=parse_qs(self.rfile.read(size).decode(),strict_parsing=True,max_num_fields=3)
            if any(len(v)!=1 for v in fields.values()):
                raise ValueError
            if self.path=="/login":
                name, password=fields['name'][0],fields['password'][0]
                if len(password)>128:
                    raise ValueError
                fresh=app.login(name,password)
                app.logout(token)
                return self.page(200,dashboard(app,fresh),fresh)
            if self.path=="/logout":
                app.logout(token)
                return self.page(200,login_form(),"")
            if self.path=="/read":
                owner=fields["owner"][0]
                if owner not in ("alice","ben"):
                    raise ValueError
                codes=app.schedule(token,owner)
                note=owner.title()+"’s schedule · "+(", ".join(codes) or "No courses yet")
            elif self.path=="/publish":
                app.publish(token,fields["code"][0])
                note="Course available in the catalog."
            elif self.path=="/enroll":
                actor,_,_=app.home(token)
                app.enroll(token,actor,fields["code"][0])
                note="Enrollment confirmed."
            else:
                return self.page(404,"Page unavailable.")
            self.page(200,f'<aside role="status">{escape(note)}</aside>'+dashboard(app,token))
        except PermissionError:
            if self.path=="/login" or token not in app.sessions:
                return self.page(403,'<aside>Sign-in required. Check your details or try later.</aside>'+login_form(),"")
            self.page(403,'<aside>Access denied. This schedule is private.</aside><a href="/">Return to dashboard</a>')
        except (ValueError, KeyError, CookieError):
            self.page(400,'Invalid input. <a href="/">Return</a>')
        except Exception:
            self.page(500,"Service unavailable.")

    def do_GET(self):
        self.handle_app(False)

    def do_POST(self):
        self.handle_app(True)

def create_server(app, port=8765):
    server=HTTPServer(("127.0.0.1",port),Handler)
    server.portal=app
    return server

def main():
    directory = Path(__file__).resolve().parent/"runtime"
    directory.mkdir(mode=0o700,exist_ok=True)
    app=Portal(directory/"registration.db")
    try:
        if not app.db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            print("First run. Create three DIFFERENT practice passphrases. Never use real passwords.")
            supplied={}
            for name in USERS:
                while True:
                    pw=getpass(f"{name} (12–128 characters, hidden): ")
                    if 12<=len(pw)<=128 and pw.strip() and pw not in supplied.values() and pw==getpass("Repeat: "):
                        supplied[name]=pw
                        break
                    print("Use a unique passphrase and enter it twice.")
            app.seed(supplied)
            supplied.clear()
            del pw
        with create_server(app) as httpd:
            print("Open http://127.0.0.1:8765/ in your browser. Press Ctrl+C to stop.",flush=True)
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        app.db.close()

if __name__=="__main__":
    main()

