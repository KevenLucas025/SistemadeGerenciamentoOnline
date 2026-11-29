document.addEventListener("DOMContentLoaded", function () {
    const elRotas = document.getElementById("rotas-navegacao-rapida");
    const rotas = elRotas ? JSON.parse(elRotas.textContent) : {};

    const elAtalhos = document.getElementById("config-atalhos-usuario");
    let atalhos = elAtalhos ? JSON.parse(elAtalhos.textContent) : {};

    let gravandoAcao = null;
    let botaoGravando = null;

    function getCSRFToken() {
        const cookie = document.cookie.split(";").find(c => c.trim().startsWith("csrftoken="));
        return cookie ? decodeURIComponent(cookie.split("=")[1]) : "";
    }

    function usuarioDigitando(el) {
        if (!el) return false;
        const tag = el.tagName.toLowerCase();
        return tag === "input" || tag === "textarea" || tag === "select" || el.isContentEditable;
    }

    function renderizarTeclasHTML(cfg) {
        const partes = [];
        if (cfg.ctrl) partes.push("<kbd>Ctrl</kbd>");
        if (cfg.alt) partes.push("<kbd>Alt</kbd>");
        if (cfg.shift) partes.push("<kbd>Shift</kbd>");
        const nomeTecla = cfg.key === "Escape" ? "Esc" : cfg.key.toUpperCase();
        partes.push(`<kbd>${nomeTecla}</kbd>`);
        return partes.join("<b>+</b>");
    }

    function correspondeAtalho(e, cfg) {
        if (!cfg) return false;
        // Ignora AltGr (Ctrl + Alt simultâneos no Windows) a menos que o usuário tenha configurado exatamente isso
        const ctrlPressionado = e.ctrlKey || e.metaKey;
        if (Boolean(cfg.ctrl) !== ctrlPressionado) return false;
        if (Boolean(cfg.alt) !== e.altKey) return false;
        if (Boolean(cfg.shift) !== e.shiftKey) return false;

        if (cfg.key === "/" && (e.key === "/" || e.code === "Slash" || e.code === "IntlRo")) {
            return true;
        }
        return e.key.toLowerCase() === String(cfg.key).toLowerCase();
    }

    function executarAcao(acao) {
        switch (acao) {
            case "dashboard":
                if (rotas.dashboard && window.location.pathname !== rotas.dashboard) window.location.href = rotas.dashboard;
                break;
            case "cadastrar_produto":
                if (rotas.cadastrar_produto && window.location.pathname !== rotas.cadastrar_produto) window.location.href = rotas.cadastrar_produto;
                break;
            case "estoque":
                if (rotas.estoque && window.location.pathname !== rotas.estoque) window.location.href = rotas.estoque;
                break;
            case "clientes":
                if (rotas.clientes && window.location.pathname !== rotas.clientes) window.location.href = rotas.clientes;
                break;
            case "usuarios":
                if (rotas.usuarios && window.location.pathname !== rotas.usuarios) window.location.href = rotas.usuarios;
                break;
            case "relatorios":
                if (rotas.relatorios && window.location.pathname !== rotas.relatorios) window.location.href = rotas.relatorios;
                break;
            case "pesquisa_global": {
                const input =
                    document.getElementById("inputPesquisaGlobal") ||
                    document.getElementById("inputPesquisaEstoque") ||
                    document.getElementById("buscaModalUsuarios") ||
                    document.querySelector('input[type="search"], input[placeholder*="Pesquisar" i], input[placeholder*="Buscar" i]');
                if (input && input.offsetParent !== null) {
                    input.focus();
                    input.select();
                }
                break;
            }
            case "exibir_atalhos": {
                const modalEl = document.getElementById("modalAtalhosSistema");
                if (modalEl) {
                    bootstrap.Modal.getOrCreateInstance(modalEl).show();
                }
                break;
            }
            case "fechar_modal": {
                document.querySelectorAll(".modal.show").forEach(m => {
                    bootstrap.Modal.getInstance(m)?.hide();
                });
                break;
            }
        }
    }

    // =====================================================
    // MODO DE EDIÇÃO NA TELA DE CONFIGURAÇÕES
    // =====================================================
    const cardConfig = document.querySelector("[data-url-salvar-atalhos]");
    const urlSalvar = cardConfig ? cardConfig.dataset.urlSalvarAtalhos : null;

    document.querySelectorAll(".btn-editar-atalho").forEach(btn => {
        btn.addEventListener("click", () => {
            if (botaoGravando) {
                botaoGravando.innerHTML = renderizarTeclasHTML(atalhos[gravandoAcao]);
                botaoGravando.classList.remove("gravando");
            }
            gravandoAcao = btn.dataset.acao;
            botaoGravando = btn;
            btn.classList.add("gravando");
            btn.innerHTML = '<span class="texto-gravando">Pressione a combinação...</span>';
        });
    });

    const btnRestaurar = document.getElementById("btnRestaurarAtalhosPadrao");
    if (btnRestaurar && urlSalvar) {
        btnRestaurar.addEventListener("click", async () => {
            const resp = await fetch(urlSalvar, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": getCSRFToken()
                },
                body: JSON.stringify({ restaurar_padrao: true })
            });
            const data = await resp.json();
            if (data.sucesso) {
                atalhos = data.atalhos;
                document.querySelectorAll(".btn-editar-atalho").forEach(btn => {
                    const acao = btn.dataset.acao;
                    if (atalhos[acao]) btn.innerHTML = renderizarTeclasHTML(atalhos[acao]);
                });
                if (typeof mostrarAlerta === "function") {
                    mostrarAlerta("Atalhos restaurados para o padrão!", "sucesso");
                }
            }
        });
    }

    // =====================================================
    // LISTENER GLOBAL DE TECLADO
    // =====================================================
    document.addEventListener("keydown", async function (e) {
        // Se estiver gravando um novo atalho na tela de configurações
        if (gravandoAcao && botaoGravando && urlSalvar) {
            e.preventDefault();
            e.stopPropagation();

            // Ignora quando o usuário aperta apenas a tecla modificadora sozinha
            if (["Control", "Alt", "Shift", "Meta", "AltGraph"].includes(e.key)) {
                return;
            }

            // Cancelar gravação com Escape (a menos que a ação editada seja o próprio fechar_modal)
            if (e.key === "Escape" && gravandoAcao !== "fechar_modal") {
                botaoGravando.innerHTML = renderizarTeclasHTML(atalhos[gravandoAcao]);
                botaoGravando.classList.remove("gravando");
                gravandoAcao = null;
                botaoGravando = null;
                return;
            }

            const teclaCapturada = e.code === "IntlRo" || e.code === "Slash" ? "/" : e.key;
            const novoAtalho = {
                ctrl: e.ctrlKey || e.metaKey,
                alt: e.altKey,
                shift: e.shiftKey,
                key: teclaCapturada.length === 1 ? teclaCapturada.toLowerCase() : teclaCapturada
            };

            const acaoAtual = gravandoAcao;
            const btnAtual = botaoGravando;
            gravandoAcao = null;
            botaoGravando = null;
            btnAtual.classList.remove("gravando");

            try {
                const resp = await fetch(urlSalvar, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": getCSRFToken()
                    },
                    body: JSON.stringify({ acao: acaoAtual, atalho: novoAtalho })
                });
                const resultado = await resp.json();

                if (resultado.sucesso) {
                    atalhos[acaoAtual] = { ...atalhos[acaoAtual], ...novoAtalho };
                    btnAtual.innerHTML = renderizarTeclasHTML(atalhos[acaoAtual]);
                    if (typeof mostrarAlerta === "function") {
                        mostrarAlerta(resultado.mensagem, "sucesso");
                    }
                } else {
                    btnAtual.innerHTML = renderizarTeclasHTML(atalhos[acaoAtual]);
                    if (typeof mostrarAlerta === "function") {
                        mostrarAlerta(resultado.mensagem, "erro");
                    }
                }
            } catch (err) {
                btnAtual.innerHTML = renderizarTeclasHTML(atalhos[acaoAtual]);
            }
            return;
        }

        // Execução normal dos atalhos
        const digitando = usuarioDigitando(document.activeElement);

        for (const [acao, cfg] of Object.entries(atalhos)) {
            if (correspondeAtalho(e, cfg)) {
                // Se estiver digitando em um input, permite apenas Escape ou atalhos com Ctrl/Meta
                if (digitando && cfg.key !== "Escape" && !cfg.ctrl) {
                    continue;
                }
                e.preventDefault();
                executarAcao(acao);
                break;
            }
        }
    });
});