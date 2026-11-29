document.addEventListener("DOMContentLoaded", () => {
    const modalEl = document.getElementById("modalSessaoExpirada");
    if (!modalEl) return;

    const minutosInatividade = parseInt(modalEl.dataset.minutosInatividade || "15", 10);
    const tempoLimiteMs = minutosInatividade * 60 * 1000;
    const urlManter = modalEl.dataset.urlManter;
    const urlEncerrar = modalEl.dataset.urlEncerrar;
    const urlLogin = modalEl.dataset.urlLogin || "/";

    const modalBootstrap = bootstrap.Modal.getOrCreateInstance(modalEl);
    const spanContador = document.getElementById("contadorSegundosSessao");
    const btnManter = document.getElementById("btnManterSessaoAtiva");
    const btnSair = document.getElementById("btnSairSessaoModal");

    const CHAVE_ATIVIDADE = "sistema_ultima_atividade_ms";
    let modalAberto = false;
    let intervaloContagem = null;
    let segundosRestantes = 30;

    function getCSRFToken() {
        const cookie = document.cookie
            .split(";")
            .map(c => c.trim())
            .find(c => c.startsWith("csrftoken="));
        return cookie ? decodeURIComponent(cookie.split("=")[1]) : "";
    }

    function registrarAtividade() {
        // Enquanto o modal de expiração estiver aberto, movimento do mouse NÃO fecha o modal
        if (modalAberto) return;
        localStorage.setItem(CHAVE_ATIVIDADE, String(Date.now()));
    }

    async function encerrarSistema() {
        clearInterval(intervaloContagem);
        localStorage.removeItem(CHAVE_ATIVIDADE);

        try {
            const resp = await fetch(urlEncerrar, {
                method: "POST",
                headers: { "X-CSRFToken": getCSRFToken() }
            });
            const data = await resp.json();
            window.location.href = data.redirect_url || urlLogin;
        } catch (e) {
            window.location.href = urlLogin;
        }
    }

    function abrirModalExpiracao() {
        if (modalAberto) return;
        modalAberto = true;
        segundosRestantes = 30;
        if (spanContador) spanContador.textContent = segundosRestantes;

        modalBootstrap.show();

        clearInterval(intervaloContagem);
        intervaloContagem = setInterval(() => {
            segundosRestantes -= 1;
            if (spanContador) {
                spanContador.textContent = Math.max(0, segundosRestantes);
            }

            if (segundosRestantes <= 0) {
                encerrarSistema();
            }
        }, 1000);
    }

    async function manterAtivo() {
        clearInterval(intervaloContagem);
        modalAberto = false;
        modalBootstrap.hide();

        const agora = String(Date.now());
        localStorage.setItem(CHAVE_ATIVIDADE, agora);

        try {
            const resp = await fetch(urlManter, {
                method: "POST",
                headers: { "X-CSRFToken": getCSRFToken() }
            });
            if (resp.status === 401) {
                window.location.href = urlLogin;
            }
        } catch (e) {
            console.error("Erro ao renovar sessão:", e);
        }
    }

    // Eventos de atividade do usuário (apenas antes do modal abrir)
    ["mousemove", "mousedown", "keydown", "scroll", "touchstart"].forEach(evt => {
        document.addEventListener(evt, registrarAtividade, { passive: true });
    });

    // Sincroniza se o usuário renovou a sessão em outra aba do navegador
    window.addEventListener("storage", (event) => {
        if (event.key === CHAVE_ATIVIDADE && event.newValue && modalAberto) {
            clearInterval(intervaloContagem);
            modalAberto = false;
            modalBootstrap.hide();
        }
    });

    btnManter?.addEventListener("click", manterAtivo);
    btnSair?.addEventListener("click", encerrarSistema);

    // Inicia marcação de atividade e verifica a cada 1 segundo
    localStorage.setItem(CHAVE_ATIVIDADE, String(Date.now()));

    setInterval(() => {
        if (modalAberto) return;
        const ultima = parseInt(localStorage.getItem(CHAVE_ATIVIDADE) || String(Date.now()), 10);
        if (Date.now() - ultima >= tempoLimiteMs) {
            abrirModalExpiracao();
        }
    }, 1000);

    // =====================================================
    // FUNÇÃO DE TESTE MANUAL PELO CONSOLE
    // =====================================================
    window.testarModalSessaoExpirada = function (segundos = 30) {
        if (modalAberto) {
            clearInterval(intervaloContagem);
            modalAberto = false;
        }

        modalAberto = true;
        segundosRestantes = Number(segundos) || 30;
        if (spanContador) {
            spanContador.textContent = segundosRestantes;
        }

        modalBootstrap.show();

        clearInterval(intervaloContagem);
        intervaloContagem = setInterval(() => {
            segundosRestantes -= 1;
            if (spanContador) {
                spanContador.textContent = Math.max(0, segundosRestantes);
            }

            if (segundosRestantes <= 0) {
                encerrarSistema();
            }
        }, 1000);
    };

    console.log("Teste do modal de sessão expirada registrado.");
});