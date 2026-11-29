document.addEventListener("DOMContentLoaded", () => {
    // =====================================================
    // WEBSOCKET (CONEXÃO EM TEMPO REAL)
    // =====================================================
    const protocolo = window.location.protocol === "https:" ? "wss:" : "ws:";
    let socket = null;

    try {
        socket = new WebSocket(`${protocolo}//${window.location.host}/ws/notificacoes/`);
    } catch (e) {
        console.warn("WebSocket não pôde ser iniciado:", e);
    }

    // =====================================================
    // ELEMENTOS DO DOM (TOPBAR E PAINEL)
    // =====================================================
    const botao = document.getElementById("botaoNotificacoes");
    const contador = document.getElementById("contadorNotificacoes");
    const painel = document.getElementById("painelNotificacoes");
    const lista = document.getElementById("listaNotificacoes");
    const btnMarcarTodasLidas = document.getElementById("btnMarcarTodasLidas");

    // =====================================================
    // ELEMENTOS DO MODAL DE HISTÓRICO COMPLETO
    // =====================================================
    const linkVerTodas = document.querySelector(".notificacoes-ver-todas");
    const modalHistoricoEl = document.getElementById("modalHistoricoNotificacoes");
    const listaHistorico = document.getElementById("listaHistoricoNotificacoes");
    const btnMarcarTodasHistorico = document.getElementById("btnMarcarTodasLidasHistorico");

    const modalHistorico = modalHistoricoEl
        ? bootstrap.Modal.getOrCreateInstance(modalHistoricoEl)
        : null;

    let quantidadeNotificacoes = 0;
    let somAtivo = false;

    // =====================================================
    // AVISO SONORO (QUANDO ATIVO NAS PREFERÊNCIAS)
    // =====================================================
    function tocarSomNotificacao() {
        try {
            const AudioCtx = window.AudioContext || window.webkitAudioContext;
            const ctx = new AudioCtx();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();

            osc.type = "sine";
            osc.frequency.setValueAtTime(880, ctx.currentTime);
            osc.frequency.exponentialRampToValueAtTime(660, ctx.currentTime + 0.18);

            gain.gain.setValueAtTime(0.12, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.25);

            osc.connect(gain);
            gain.connect(ctx.destination);

            osc.start();
            osc.stop(ctx.currentTime + 0.25);
        } catch (e) {}
    }

    // =====================================================
    // 1. ATUALIZAR CONTADOR DE NÃO LIDAS (BADGE)
    // =====================================================
    function atualizarContador() {
        if (!contador) return;

        if (quantidadeNotificacoes <= 0) {
            contador.textContent = "";
            contador.style.display = "none";
        } else {
            contador.textContent = quantidadeNotificacoes > 99 ? "99+" : quantidadeNotificacoes;
            contador.style.display = "flex";
        }
    }

    // =====================================================
    // 2. CARREGAR NOTIFICAÇÕES RECENTES DO BANCO
    // =====================================================
    function carregarNotificacoes(dispararSom = false) {
        fetch("/notificacoes/")
            .then(response => response.json())
            .then(data => {
                if (!data.sucesso) return;

                somAtivo = Boolean(data.som_ativo);
                quantidadeNotificacoes = data.quantidade_nao_lidas || 0;
                atualizarContador();

                if (dispararSom && somAtivo) {
                    tocarSomNotificacao();
                }

                if (!lista) return;
                lista.innerHTML = "";

                if (!data.notificacoes || data.notificacoes.length === 0) {
                    lista.innerHTML = `
                        <div class="sem-notificacoes">
                            <div class="sem-notificacoes-icone">
                                <i class="fa-regular fa-bell-slash"></i>
                            </div>
                            <p>Nenhuma notificação por aqui.</p>
                            <span>Você está em dia com todas as suas tarefas!</span>
                        </div>
                    `;
                    return;
                }

                data.notificacoes.forEach(notificacao => {
                    adicionarNotificacao(notificacao, false);
                });
            })
            .catch(error => {
                console.error("Erro ao carregar notificações:", error);
            });
    }

    // =====================================================
    // 3. RENDERIZAR ITEM DE NOTIFICAÇÃO NA LISTA
    // =====================================================
    function montarItemNotificacao(notificacao, noHistorico = false) {
        const elemento = document.createElement("div");
        elemento.className = `item-notificacao ${!notificacao.lida ? "nao-lida" : ""}`;
        elemento.dataset.id = notificacao.id;

        if (notificacao.url_destino) {
            elemento.style.cursor = "pointer";
        }

        // Ícone contextual por tipo
        let iconeClasse = "fa-solid fa-bell";
        let iconeTipo = "";

        if (notificacao.tipo === "sucesso" || notificacao.tipo === "cadastro") {
            iconeClasse = "fa-solid fa-circle-check";
            iconeTipo = "sucesso";
        } else if (notificacao.tipo === "alerta" || notificacao.tipo === "alteracao") {
            iconeClasse = "fa-solid fa-sliders";
            iconeTipo = "alerta";
        } else if (notificacao.tipo === "erro") {
            iconeClasse = "fa-solid fa-circle-xmark";
            iconeTipo = "erro";
        }

        const tituloHtml = notificacao.titulo && notificacao.titulo !== "Notificação do sistema"
            ? `<strong class="item-notificacao-titulo d-block mb-1">${notificacao.titulo}</strong>`
            : "";

        const linkIndicadorHtml = notificacao.url_destino
            ? (noHistorico
                ? `<button type="button" class="btn btn-sm btn-outline-info ms-auto btn-acessar-historico" style="font-size: 0.75rem; padding: 2px 10px;">
                       <i class="fa-solid fa-arrow-up-right-from-square me-1"></i> Acessar
                   </button>`
                : `<span class="ms-2 text-info" style="font-size: 0.72rem; font-weight: 600;">
                       <i class="fa-solid fa-arrow-up-right-from-square"></i> Acessar
                   </span>`)
            : "";

        elemento.innerHTML = `
            <div class="item-notificacao-icone ${iconeTipo}">
                <i class="${iconeClasse}"></i>
            </div>
            <div class="item-notificacao-conteudo w-100">
                ${tituloHtml}
                <span class="item-notificacao-mensagem">${notificacao.mensagem}</span>
                <div class="d-flex align-items-center justify-content-between mt-1">
                    <span class="item-notificacao-data">
                        <i class="fa-regular fa-clock"></i> ${notificacao.criado_em || "-"}
                    </span>
                    ${linkIndicadorHtml}
                </div>
            </div>
        `;

        elemento.addEventListener("click", async () => {
            await marcarComoLida(elemento, notificacao.id);

            if (notificacao.url_destino) {
                if (noHistorico && modalHistorico) {
                    modalHistorico.hide();
                }
                window.location.href = notificacao.url_destino;
            }
        });

        return elemento;
    }

    function adicionarNotificacao(notificacao, nova = true) {
        if (!lista) return;

        const semNotificacoes = lista.querySelector(".sem-notificacoes");
        if (semNotificacoes) {
            semNotificacoes.remove();
        }

        const elemento = montarItemNotificacao(notificacao);

        if (nova) {
            lista.prepend(elemento);
        } else {
            lista.appendChild(elemento);
        }
    }

    // =====================================================
    // 4. MARCAR NOTIFICAÇÃO INDIVIDUAL COMO LIDA
    // =====================================================
    async function marcarComoLida(elemento, notificacaoId) {
        if (!elemento.classList.contains("nao-lida")) return;

        try {
            const response = await fetch(`/notificacoes/${notificacaoId}/ler/`, {
                method: "POST",
                headers: {
                    "X-CSRFToken": getCSRFToken()
                }
            });
            const data = await response.json();
            if (!data.sucesso) return;

            elemento.classList.remove("nao-lida");

            document.querySelectorAll(`.item-notificacao[data-id="${notificacaoId}"]`).forEach(el => {
                el.classList.remove("nao-lida");
            });

            quantidadeNotificacoes = Math.max(0, quantidadeNotificacoes - 1);
            atualizarContador();
        } catch (error) {
            console.error("Erro ao marcar notificação como lida:", error);
        }
    }

    // =====================================================
    // 5. MARCAR TODAS AS NOTIFICAÇÕES COMO LIDAS
    // =====================================================
    function marcarTodasComoLidasServidor() {
        fetch("/notificacoes/ler-todas/", {
            method: "POST",
            headers: {
                "X-CSRFToken": getCSRFToken()
            }
        })
        .then(res => res.json())
        .then(data => {
            if (data.sucesso) {
                document.querySelectorAll(".item-notificacao.nao-lida").forEach(item => {
                    item.classList.remove("nao-lida");
                });

                quantidadeNotificacoes = 0;
                atualizarContador();

                if (typeof mostrarAlerta === "function") {
                    mostrarAlerta("Todas as notificações foram marcadas como lidas!", "sucesso");
                }
            }
        })
        .catch(err => {
            console.error("Erro ao marcar todas como lidas:", err);
        });
    }

    if (btnMarcarTodasLidas) {
        btnMarcarTodasLidas.addEventListener("click", (e) => {
            e.stopPropagation();
            marcarTodasComoLidasServidor();
        });
    }

    if (btnMarcarTodasHistorico) {
        btnMarcarTodasHistorico.addEventListener("click", (e) => {
            e.stopPropagation();
            marcarTodasComoLidasServidor();
        });
    }

    // =====================================================
    // 6. CARREGAR E EXIBIR HISTÓRICO COMPLETO (MODAL)
    // =====================================================
    function abrirHistoricoCompleto() {
        if (!listaHistorico) return;

        listaHistorico.innerHTML = `
            <div class="text-center py-5 text-secondary">
                <i class="fa-solid fa-spinner fa-spin fa-2x mb-2"></i>
                <p>Carregando histórico...</p>
            </div>
        `;

        if (painel) painel.classList.remove("aberto");
        if (modalHistorico) modalHistorico.show();

        fetch("/notificacoes/historico/")
            .then(res => res.json())
            .then(data => {
                if (!data.sucesso || !data.notificacoes || data.notificacoes.length === 0) {
                    listaHistorico.innerHTML = `
                        <div class="sem-notificacoes py-5">
                            <div class="sem-notificacoes-icone">
                                <i class="fa-regular fa-bell-slash"></i>
                            </div>
                            <p>Nenhuma notificação encontrada no histórico.</p>
                        </div>
                    `;
                    return;
                }

                listaHistorico.innerHTML = "";
                data.notificacoes.forEach(n => {
                    listaHistorico.appendChild(montarItemNotificacao(n, true));
                });
            })
            .catch(err => {
                console.error("Erro ao carregar histórico:", err);
                listaHistorico.innerHTML = `<p class="text-danger text-center py-4">Erro ao carregar notificações.</p>`;
            });
    }

    if (linkVerTodas) {
        linkVerTodas.addEventListener("click", (e) => {
            e.preventDefault();
            abrirHistoricoCompleto();
        });
    }

    // =====================================================
    // 7. BOTÃO DO SINO (ABRIR / FECHAR DROPDOWN)
    // =====================================================
    if (botao && painel) {
        botao.addEventListener("click", (event) => {
            event.preventDefault();
            event.stopPropagation();
            painel.classList.toggle("aberto");
        });
    }

    // =====================================================
    // 8. CLICAR FORA (FECHAR DROPDOWN)
    // =====================================================
    document.addEventListener("click", (event) => {
        if (!painel || !botao) return;

        if (!painel.contains(event.target) && !botao.contains(event.target)) {
            painel.classList.remove("aberto");
        }
    });

    // =====================================================
    // 9. EVENTOS DO WEBSOCKET
    // =====================================================
    if (socket) {
        socket.onopen = () => {
            console.log("WebSocket de notificações conectado.");
        };

        socket.onmessage = (evento) => {
            try {
                const dados = JSON.parse(evento.data);
                console.log("Nova notificação recebida via WebSocket:", dados);
                carregarNotificacoes(true);
            } catch (err) {
                console.error("Erro ao processar mensagem do WebSocket:", err);
            }
        };

        socket.onclose = () => {
            console.log("WebSocket de notificações desconectado.");
        };

        socket.onerror = (erro) => {
            console.error("Erro no WebSocket:", erro);
        };
    }

    // =====================================================
    // 10. CSRF TOKEN HELPER
    // =====================================================
    function getCSRFToken() {
        const cookies = document.cookie.split(";");
        for (const cookie of cookies) {
            const [nome, valor] = cookie.trim().split("=");
            if (nome === "csrftoken") {
                return decodeURIComponent(valor);
            }
        }
        return "";
    }

    // =====================================================
    // INICIALIZAÇÃO AUTOMÁTICA
    // =====================================================
    carregarNotificacoes(false);
});