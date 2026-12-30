import json, os, re, datetime as dt, urllib.request, urllib.parse
MESES = dict(jan=1,fev=2,mar=3,abr=4,mai=5,jun=6,jul=7,ago=8,set=9,out=10,nov=11,dez=12)

def ler_legenda(texto, postado):
    """Devolve data, hora e preço achados na legenda, ou None se não houver data."""
    m = re.search(r'\b(\d{1,2})\s*(?:/|\.|\s+de\s+)\s*(\d{1,2}(?!\d)|(?:jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)[a-zç]*)', texto, re.I)
    if not m: return None
    mes = m[2].lower()
    mes = int(mes) if mes.isdigit() else MESES[mes[:3]]
    try:
        data = dt.date(postado.year, mes, int(m[1]))
        if data < postado - dt.timedelta(days=7): data = data.replace(year=data.year + 1)
    except ValueError:
        return None
    h = re.search(r'\b([01]?\d|2[0-3])\s*h\s*([0-5]\d)?\b', texto, re.I)
    p = re.search(r'R\$\s*\d+(?:,\d{2})?', texto)
    return {"data": data.isoformat(), "hora": h[0] if h else "", "preco": p[0] if p else ""}

def posts(usuario):
    campos = f"business_discovery.username({usuario}){{media.limit(12){{caption,permalink,timestamp}}}}"
    q = urllib.parse.urlencode({"fields": campos, "access_token": os.environ["IG_TOKEN"]})
    versao = os.environ.get("API_VERSION") or "v23.0"
    url = f"https://graph.facebook.com/{versao}/{os.environ['IG_USER_ID']}?{q}"
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)["business_discovery"]["media"]["data"]

def main():
    with open("automaticos.json", encoding="utf-8") as f:
        eventos = {e["id"]: e for e in json.load(f)}
    falhas = 0
    contas = [l.split() for l in open("lugares.txt") if l.strip() and not l.startswith("#")]
    for conta, *filtro in contas:
        conta = conta.lstrip("@")
        try:
            for p in posts(conta):
                texto = p.get("caption", "")
                if filtro and filtro[0].lower() not in texto.lower(): continue
                achado = ler_legenda(texto, dt.date.fromisoformat(p["timestamp"][:10]))
                if achado:
                    eventos[p["permalink"]] = {"id": p["permalink"], "nome": texto.split("\n")[0][:70],
                        "local": "@" + conta, "link": p["permalink"], "revisar": True, **achado}
        except Exception as erro:
            falhas += 1
            print(f"Falhou em {conta}: {type(erro).__name__} {getattr(erro, 'code', '')}")
    with open("automaticos.json", "w", encoding="utf-8") as f:
        json.dump(list(eventos.values()), f, ensure_ascii=False, indent=1)
    if contas and falhas == len(contas): raise SystemExit("Nenhuma conta funcionou: confira o token.")

if __name__ == "__main__": main()
