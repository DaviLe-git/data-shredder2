"""Brasil Pack — plugin oficial do Data Shredder para dados brasileiros.

Consultas e remoções para nomes, números de telefone e cadastros do Brasil:

  * 12 corretores/diretórios brasileiros reais com canal de remoção LGPD
  * dorks BR em português (nome + CPF, telefone, sites de consulta)
  * sites BR no dork de people-search (escavador, jusbrasil, telelistas, tellows…)

Regras de ouro do plugin (PLUGINS.md): português no NOTES, URLs verificadas
manualmente, opt-outs manuais assistidos — nunca automatizados.
"""
from urllib.parse import quote_plus

ID = "brasil"
LABEL = "Brasil"
NOTES = (
    "12 corretores/diretórios BR com canal de remoção LGPD + dorks de nome/CPF/"
    "telefone + plataformas BR no footprint. Sites BR costumam bloquear IPs de "
    "datacenter; resultados ERROR no footprint são esperados fora de conexão "
    "residencial."
)

# ---------------------------------------------------------------------------
# 1 · Corretores e diretórios brasileiros (canais de remoção verificados)
# ---------------------------------------------------------------------------
BROKERS = [
    dict(id="escavador", name="Escavador", category="People search", region="BR",
         optout_url="https://suporte.escavador.com/hc/pt-br/articles/42999515633819-Como-solicitar-a-remo%C3%A7%C3%A3o-de-informa%C3%A7%C3%B5es-no-Escavador",
         difficulty="Medium",
         verification="Form na página do processo",
         days="dias",
         notes="Abra a página do seu nome/processo → 'Remover informações'. "
              "Alternativa: pedido formal citando LGPD art. 18, VI."),
    dict(id="jusbrasil", name="Jusbrasil", category="People search", region="BR",
         optout_url="https://suporte.jusbrasil.com.br/hc/pt-br/articles/360045174831-Meu-nome-est%C3%A1-no-Jusbrasil-O-que-posso-fazer",
         difficulty="Medium",
         verification="Identificação do titular",
         days="dias",
         notes="Solicite a desidentificação do seu nome (você deve ser o titular "
              "dos dados). Peça também privacidade nas peças processuais."),
    dict(id="telelistas", name="TeleListas.net", category="Phone directory", region="BR",
         optout_url="https://www.telelistas.net/privacidade",
         difficulty="Easy",
         verification="Pedido à equipe do site",
         days="dias",
         notes="Pela política de privacidade: solicitação de exclusão definitiva "
              "dos seus dados da lista telefônica."),
    dict(id="tellows-br", name="tellows Brasil", category="Phone directory", region="BR",
         optout_url="https://www.tellows.com.br",
         difficulty="Easy",
         verification="Avaliação do número no site",
         days="horas-dias",
         notes="Se seu número está avaliado (site:tellows.com.br + número no "
              "Google), peça a remoção da avaliação/comentários ao tellows."),
    dict(id="qualempresameligou", name="Qual Empresa Me Ligou (Anatel)", category="Phone directory", region="BR",
         optout_url="https://www.qualempresameligou.com.br",
         difficulty="Easy",
         verification="Consulta pública Anatel",
         days="n/a",
         notes="Plataforma oficial da Anatel para consulta de ligações abusivas "
              "de telemarketing (números que ligam para você; dados públicos "
              "da operadora/razão social)."),
    dict(id="truecaller-br", name="Truecaller (BR)", category="Phone directory", region="BR",
         optout_url="https://www.truecaller.com/unlisting",
         difficulty="Easy",
         verification="Form no site",
         days="~24h",
         notes="Deslistar seu número brasileiro do Truecaller; mesmo canal do "
              "catálogo global, listado aqui para o fluxo BR."),
    dict(id="nao-me-perturbe", name="Não Me Perturbe (Anatel)", category="Do-not-call list", region="BR",
         optout_url="https://www.naomeperturbe.com.br",
         difficulty="Easy",
         verification="Cadastro do número",
         days="imediato/efetivação em até 30 dias",
         notes="Cadastro nacional da Anatel que bloqueia telemarketing ativo "
              "das operadoras de telecom (não é remoção de lista, é bloqueio)."),
    dict(id="nao-me-ligue-sp", name="Não Me Ligue (Procon-SP)", category="Do-not-call list", region="BR",
         optout_url="https://bloqueio.procon.sp.gov.br",
         difficulty="Easy",
         verification="Cadastro Procon-SP",
         days="até 30 dias",
         notes="Bloqueio de telemarketing para números de telefone de todo o "
              "Brasil com área de cobertura do Procon-SP (consumidor pode ser "
              "de qualquer UF)."),
    dict(id="cnpjbiz", name="CNPJ Biz", category="B2B / professional", region="BR",
         optout_url="https://cnpj.biz/contato",
         difficulty="Easy",
         verification="Form de contato",
         days="dias",
         notes="Página de contato → motivo 'Gerenciar meus dados' → 'Ocultar "
              "minha …'. Divulga dados de sócios (nome, CPF parcial, endereço)."),
    dict(id="casadosdados", name="Casa dos Dados", category="B2B / professional", region="BR",
         optout_url="https://casadosdados.com.br",
         difficulty="Medium",
         verification="Contato com a equipe",
         days="dias",
         notes="Portal de consulta de CNPJ que exibe dados de sócios; solicite "
              "ocultação/ remoção dos seus dados pessoais à equipe."),
    dict(id="google-results-br", name="Google 'Results about you' (BR)", category="Search engine", region="BR",
         optout_url="https://support.google.com/websearch/answer/12719076",
         difficulty="Easy",
         verification="Google account",
         days="dias-semanas",
         notes="Ferramenta oficial do Google para pedir remoção de resultados "
              "com seus dados pessoais (telefone, e-mail, CPF…)."),
    dict(id="fala-br", name="Fala.br (CGU)", category="LGPD enforcement", region="BR",
         optout_url="https://falabr.cgu.gov.br",
         difficulty="Medium",
         verification="gov.br account",
         days="varia (órgão)",
         notes="Se uma empresa não respondeu ao pedido LGPD em 15 dias, "
              "registre reclamação no Fala.br para o órgão fiscalizador. "
              "Atalho oficial do gov.br para exercer direitos do titular."),
]

# ---------------------------------------------------------------------------
# 2 · Dorks brasileiros (nome/CPF/telefone) — gerados a partir do perfil
# ---------------------------------------------------------------------------
def DORKS(profile: dict) -> list[tuple[str, str]]:
    """Dorks de auto-OSINT em português para o perfil BR."""
    pairs: list[tuple[str, str]] = []
    name = (profile.get("name") or "").strip()
    phone = (profile.get("phone") or "").strip()
    city = (profile.get("city") or "").strip()
    cpf = (profile.get("cpf") or "").strip()  # only if you choose to fill it

    if name:
        query = f'"{name}" "{city}"' if city else f'"{name}"'
        pairs.append(("BR · Nome (+ cidade)", query))
        pairs.append(
            (
                "BR · Nome em sites de consulta",
                f'"{name}" (site:escavador.com OR site:jusbrasil.com.br OR '
                f'site:consultasdtr.com.br OR site:telelistas.net)',
            )
        )
        pairs.append(
            (
                "BR · Nome com CPF em documentos",
                f'"{name}" (CPF OR "cadastro nacional" OR filetype:pdf)',
            )
        )
    if cpf:
        pairs.append(("BR · CPF em vazamentos/documentos", f'"{cpf}"'))
    if phone:
        pairs.append(
            (
                "BR · Telefone em sites de consulta reversa",
                f'"{phone}" (site:tellows.com.br OR site:qualempresameligou.com.br)',
            )
        )
    return pairs


# ---------------------------------------------------------------------------
# 3 · Sites BR adicionados ao dork "nome em sites de people-search"
# ---------------------------------------------------------------------------
DORK_SITES = [
    "escavador.com",
    "jusbrasil.com.br",
    "consultasdtr.com.br",
    "telelistas.net",
    "tellows.com.br",
    "qualempresameligou.com.br",
]

# ---------------------------------------------------------------------------
# 4 · Plataformas BR no footprint scan (perfis públicos com handle)
# ---------------------------------------------------------------------------
PLATFORMS = [
    # TabNews: "/{handle}" renderiza perfil público; IP de datacenter costuma
    # tomar 403 (mesma heurística de erro tratado do GitLab/HN).
    dict(name="TabNews", url="https://www.tabnews.com.br/{u}"),
]
