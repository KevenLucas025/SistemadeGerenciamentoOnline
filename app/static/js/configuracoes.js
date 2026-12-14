document.addEventListener("DOMContentLoaded", function () {

    // =====================================================
    // ELEMENTOS PRINCIPAIS
    // =====================================================

    const form = document.getElementById("formConfiguracoes");

    const navItems = document.querySelectorAll(".config-nav-item");
    const sections = document.querySelectorAll(".config-section");

    const statusSalvamento = document.getElementById("statusSalvamento");

    const btnSalvar = document.getElementById("btnSalvarConfiguracoes");
    const btnDescartar = document.getElementById("btnDescartarConfiguracoes");

    let alteracoesPendentes = false;
    let formularioSendoEnviado = false;


    // =====================================================
    // NAVEGAÇÃO
    // =====================================================

    if (navItems.length === 0 || sections.length === 0) {
        console.error("Menu lateral ou seções de configurações não encontrados.");
        return;
    }

    function abrirCategoria(categoria) {

        const secaoSelecionada = document.getElementById(`section-${categoria}`);

        if (!secaoSelecionada) {
            console.error(`Seção não encontrada: section-${categoria}`);
            return;
        }

        navItems.forEach(item => {

            const selecionado = item.dataset.section === categoria;

            item.classList.toggle("active", selecionado);
            item.setAttribute("aria-current", selecionado ? "page" : "false");

        });

        sections.forEach(section => {
            section.classList.remove("active");
        });

        secaoSelecionada.classList.add("active");
    }

    document.addEventListener("click", function (event) {

        const botao = event.target.closest(".config-nav-item");

        if (!botao) return;

        event.preventDefault();

        abrirCategoria(botao.dataset.section);

    });

    const parametros = new URLSearchParams(window.location.search);
    const categoriaInicial = parametros.get("aba");

    const categoriaValida = Array.from(navItems).some(item =>
        item.dataset.section === categoriaInicial &&
        document.getElementById(`section-${categoriaInicial}`)
    );

    abrirCategoria(categoriaValida ? categoriaInicial : "geral");


    // =====================================================
    // VERIFICAR FORMULÁRIO
    // =====================================================

    if (!form) {
        console.error("Formulário #formConfiguracoes não encontrado.");
        return;
    }


    // =====================================================
    // GERENCIAMENTO DE TEMA
    // =====================================================

    const campoTema = form.querySelector('[name="preferencias-tema"]');

    const CHAVE_TEMA = "tema_usuario";

    // Recupera o tema salvo anteriormente no navegador.
    const temaOriginal =
        localStorage.getItem(CHAVE_TEMA) ||
        document.documentElement.dataset.theme ||
        "escuro";

    function aplicarTema(tema, salvarLocal = true) {

        const temasValidos = [
            "escuro",
            "claro",
            "automatico"
        ];

        if (!temasValidos.includes(tema)) {
            tema = "escuro";
        }

        // Aplica o tema visualmente.
        document.documentElement.dataset.theme = tema;

        // Salva a preferência no navegador.
        if (salvarLocal) {
            localStorage.setItem(CHAVE_TEMA, tema);
        }
    }

    if (campoTema) {

        // Recupera e aplica o tema selecionado.
        aplicarTema(campoTema.value);

        // Pré-visualização e persistência ao alterar.
        campoTema.addEventListener("change", function () {

            aplicarTema(this.value);

        });

    }


    // =====================================================
    // OCULTAR INDICADORES
    // =====================================================

    function ocultarIndicadores() {

        if (statusSalvamento) {
            statusSalvamento.style.display = "none";
        }

    }


    // =====================================================
    // ATUALIZAR STATUS DAS ALTERAÇÕES
    // =====================================================

    function atualizarStatus(pendente) {

        alteracoesPendentes = pendente;

        if (!statusSalvamento) return;

        if (pendente) {

            statusSalvamento.style.display = "";

            statusSalvamento.classList.add("pendente");
            statusSalvamento.classList.remove("erro");

            statusSalvamento.innerHTML = `
                <i class="fa-solid fa-circle-exclamation"></i>
                Alterações não salvas
            `;

        } else {

            statusSalvamento.classList.remove("pendente", "erro");

            ocultarIndicadores();

        }

    }


    // =====================================================
    // DETECTAR ALTERAÇÕES (IGNORANDO O CARD DE COMUNICADO)
    // =====================================================

    const IDS_COMUNICADO = [
        "comunicadoTitulo",
        "comunicadoMensagem",
        "comunicadoUrlSelect",
        "comunicadoUrlCustom",
        "comunicadoTipo"
    ];

    function pertenceAoComunicado(elemento) {
        return (
            IDS_COMUNICADO.includes(elemento.id) ||
            Boolean(elemento.closest(".config-card-comunicado"))
        );
    }

    form.addEventListener("input", function (event) {
        if (pertenceAoComunicado(event.target)) return;

        if (event.target.matches("input, select, textarea")) {
            atualizarStatus(true);
        }
    });

    form.addEventListener("change", function (event) {
        if (pertenceAoComunicado(event.target)) return;

        if (event.target.matches("input, select, textarea")) {
            atualizarStatus(true);
        }
    });


    // =====================================================
    // BOTÃO SALVAR
    // =====================================================

    if (btnSalvar) {

        btnSalvar.addEventListener("click", function () {
            form.requestSubmit();
        });

    }


    // =====================================================
    // DESCARTAR ALTERAÇÕES
    // =====================================================

    if (btnDescartar) {

        btnDescartar.addEventListener("click", function () {

            if (!alteracoesPendentes) return;

            const confirmar = window.confirm(
                "Deseja descartar todas as alterações realizadas?"
            );

            if (!confirmar) return;

            form.reset();

            // Restaura o tema que estava salvo no banco
            if (campoTema) {

                aplicarTema(temaOriginal);

                campoTema.value = temaOriginal;

            }

            atualizarStatus(false);

        });

    }


    // =====================================================
    // ENVIO DO FORMULÁRIO
    // =====================================================

    form.addEventListener("submit", function () {

        // Informa que a navegação é consequência do salvamento
        formularioSendoEnviado = true;
        alteracoesPendentes = false;

        if (statusSalvamento) {

            statusSalvamento.style.display = "";
            statusSalvamento.classList.remove("pendente");

            statusSalvamento.innerHTML = `
                <i class="fa-solid fa-spinner fa-spin"></i>
                Salvando...
            `;

        }

        if (btnSalvar) {

            btnSalvar.disabled = true;

            btnSalvar.innerHTML = `
                <i class="fa-solid fa-spinner fa-spin"></i>
                Salvando...
            `;

        }

    });


    // =====================================================
    // MENSAGENS DE FEEDBACK
    // =====================================================

    function configurarMensagens() {

        const mensagens = document.querySelectorAll(".config-mensagem.success");

        mensagens.forEach(mensagem => {

            if (mensagem.dataset.tempoConfigurado === "true") return;

            mensagem.dataset.tempoConfigurado = "true";

            setTimeout(() => {

                mensagem.style.transition =
                    "opacity 0.4s ease, transform 0.4s ease";

                mensagem.style.opacity = "0";
                mensagem.style.transform = "translateY(-8px)";
                mensagem.style.pointerEvents = "none";

                setTimeout(() => {
                    mensagem.remove();
                }, 400);

            }, 4000);

        });

    }

    configurarMensagens();


    // =====================================================
    // AVISO AO SAIR COM ALTERAÇÕES PENDENTES
    // =====================================================
    window.addEventListener("beforeunload", function (event) {

        // Não exibe aviso quando o formulário está sendo salvo
        if (formularioSendoEnviado) return;

        if (alteracoesPendentes) {

            event.preventDefault();
            event.returnValue = "";

        }

    });


    // =====================================================
    // MODAL DE INTERVALO DE ALERTA DE ESTOQUE
    // =====================================================
    const REGRAS_INTERVALO = {
        minutos: { min: 5, max: 30, rotulo: "Minuto(s)", dica: "Para minutos, informe um valor entre 5 e 30." },
        horas:   { min: 1, max: 8,  rotulo: "Hora(s)",   dica: "Para horas, informe um valor entre 1 e 8." },
        dias:    { min: 1, max: 30, rotulo: "Dia(s)",    dica: "Para dias, informe um valor entre 1 e 30." },
        meses:   { min: 1, max: 12, rotulo: "Mês(es)",   dica: "Para meses, informe um valor entre 1 e 12." },
        anos:    { min: 1, max: 5,  rotulo: "Ano(s)",    dica: "Para anos, informe um valor entre 1 e 5." }
    };

    const btnAbrirModalIntervalo = document.getElementById("btnAbrirModalIntervaloEstoque");
    const modalIntervaloEl = document.getElementById("modalIntervaloAlertaEstoque");
    const inputHiddenValor = document.getElementById("id_intervalo_alerta_estoque_valor");
    const inputHiddenUnidade = document.getElementById("id_intervalo_alerta_estoque_unidade");
    const textoResumo = document.getElementById("textoResumoIntervaloEstoque");

    const selectModalUnidade = document.getElementById("selectModalUnidadeAlerta");
    const inputModalValor = document.getElementById("inputModalValorAlerta");
    const labelLimiteUnidade = document.getElementById("labelLimiteUnidade");
    const dicaLimiteIntervalo = document.getElementById("dicaLimiteIntervalo");
    const erroModalIntervalo = document.getElementById("erroModalIntervaloAlerta");
    const btnConfirmarIntervalo = document.getElementById("btnConfirmarIntervaloAlerta");

    function atualizarRegrasModalIntervalo(unidade, ajustarValor = true) {
        const regra = REGRAS_INTERVALO[unidade] || REGRAS_INTERVALO.horas;
        inputModalValor.min = regra.min;
        inputModalValor.max = regra.max;
        labelLimiteUnidade.textContent = `Mínimo: ${regra.min} | Máximo: ${regra.max}`;
        dicaLimiteIntervalo.textContent = regra.dica;
        erroModalIntervalo.classList.add("d-none");

        if (ajustarValor) {
            const atual = Number(inputModalValor.value) || regra.min;
            if (atual < regra.min) inputModalValor.value = regra.min;
            if (atual > regra.max) inputModalValor.value = regra.max;
        }
    }

    if (btnAbrirModalIntervalo && modalIntervaloEl) {
        const modalIntervalo = bootstrap.Modal.getOrCreateInstance(modalIntervaloEl);

        btnAbrirModalIntervalo.addEventListener("click", () => {
            const unidadeAtual = inputHiddenUnidade.value || "horas";
            const valorAtual = inputHiddenValor.value || "4";

            selectModalUnidade.value = unidadeAtual;
            inputModalValor.value = valorAtual;
            atualizarRegrasModalIntervalo(unidadeAtual, false);
            modalIntervalo.show();
        });

        selectModalUnidade.addEventListener("change", () => {
            atualizarRegrasModalIntervalo(selectModalUnidade.value, true);
        });

        btnConfirmarIntervalo.addEventListener("click", () => {
            const unidade = selectModalUnidade.value;
            const regra = REGRAS_INTERVALO[unidade];
            const valor = Number(inputModalValor.value);

            if (!Number.isInteger(valor) || valor < regra.min || valor > regra.max) {
                erroModalIntervalo.textContent = `Digite um número inteiro entre ${regra.min} e ${regra.max}.`;
                erroModalIntervalo.classList.remove("d-none");
                return;
            }

            inputHiddenUnidade.value = unidade;
            inputHiddenValor.value = valor;
            textoResumo.textContent = `${valor} ${regra.rotulo}`;

            // Dispara evento 'change' para marcar que há alterações pendentes de salvamento
            inputHiddenValor.dispatchEvent(new Event("change", { bubbles: true }));
            modalIntervalo.hide();
        });
    }


    // =====================================================
    // DISPARAR COMUNICADO GLOBAL (SUPERUSUÁRIO)
    // =====================================================
    const selectComunicadoUrl = document.getElementById("comunicadoUrlSelect");
    const wrapperComunicadoUrl = document.getElementById("selectComunicadoUrlWrapper");
    const inputComunicadoUrlCustom = document.getElementById("comunicadoUrlCustom");

    function alternarCampoRotaPersonalizada() {
        if (!selectComunicadoUrl || !inputComunicadoUrlCustom) return;

        if (selectComunicadoUrl.value === "__personalizada__") {
            inputComunicadoUrlCustom.classList.remove("d-none");
            inputComunicadoUrlCustom.focus();
        } else {
            inputComunicadoUrlCustom.classList.add("d-none");
            inputComunicadoUrlCustom.value = "";
        }
    }

    selectComunicadoUrl?.addEventListener("change", alternarCampoRotaPersonalizada);

    wrapperComunicadoUrl?.addEventListener("click", (event) => {
        if (event.target.closest(".select-custom-option")) {
            setTimeout(alternarCampoRotaPersonalizada, 0);
        }
    });

    document.getElementById("btnDispararComunicado")?.addEventListener("click", async function () {
        const btn = this;
        const url = btn.dataset.url;
        const titulo = document.getElementById("comunicadoTitulo").value.trim();
        const mensagem = document.getElementById("comunicadoMensagem").value.trim();
        const tipo = document.getElementById("comunicadoTipo").value;

        const isPersonalizada = selectComunicadoUrl?.value === "__personalizada__";
        const url_destino = isPersonalizada
            ? inputComunicadoUrlCustom.value.trim()
            : (selectComunicadoUrl?.value || "");

        if (!titulo || !mensagem) {
            if (typeof mostrarAlerta === "function") {
                mostrarAlerta("Preencha o título e a mensagem antes de enviar.", "Atenção");
            } else {
                alert("Preencha o título e a mensagem antes de enviar.");
            }
            return;
        }

        if (isPersonalizada && !url_destino) {
            if (typeof mostrarAlerta === "function") {
                mostrarAlerta("Digite a rota personalizada (ex: /bi/) antes de enviar.", "Atenção");
            } else {
                alert("Digite a rota personalizada (ex: /bi/) antes de enviar.");
            }
            inputComunicadoUrlCustom.focus();
            return;
        }

        const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]")?.value || "";
        btn.disabled = true;

        try {
            const resp = await fetch(url, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": csrfToken
                },
                body: JSON.stringify({ tipo, titulo, mensagem, url_destino })
            });

            const data = await resp.json();

            if (data.sucesso) {
                document.getElementById("comunicadoTitulo").value = "";
                document.getElementById("comunicadoMensagem").value = "";
                if (inputComunicadoUrlCustom) {
                    inputComunicadoUrlCustom.value = "";
                }
                if (typeof mostrarAlerta === "function") {
                    mostrarAlerta(data.mensagem, "Sucesso");
                }
            } else {
                if (typeof mostrarAlerta === "function") {
                    mostrarAlerta(data.mensagem || "Erro ao enviar comunicado.", "Erro");
                } else {
                    alert(data.mensagem || "Erro ao enviar comunicado.");
                }
            }
        } catch (erro) {
            console.error("Erro ao disparar comunicado:", erro);
        } finally {
            btn.disabled = false;
        }
    });


    // =====================================================
    // RESTAURAR BACKUP DO SISTEMA (SUPERUSUÁRIO)
    // =====================================================
    function notificarBackup(mensagem, tipo = "Erro") {
        // 1. Usa o alerta padrão do sistema se estiver disponível
        if (typeof mostrarAlerta === "function") {
            mostrarAlerta(mensagem, tipo);
        }

        // 2. Também exibe feedback visual dentro do próprio modal
        const modalBody = document.querySelector("#modalRestaurarBackup .modal-manutencao-body");
        if (!modalBody) {
            if (typeof mostrarAlerta !== "function") alert(mensagem);
            return;
        }

        let boxAviso = document.getElementById("feedbackRestauracaoBackup");
        if (!boxAviso) {
            boxAviso = document.createElement("div");
            boxAviso.id = "feedbackRestauracaoBackup";
            boxAviso.style.marginTop = "14px";
            boxAviso.style.padding = "10px 12px";
            boxAviso.style.borderRadius = "8px";
            boxAviso.style.fontSize = "12.5px";
            boxAviso.style.fontWeight = "500";
            modalBody.appendChild(boxAviso);
        }

        if (tipo === "Sucesso") {
            boxAviso.style.backgroundColor = "rgba(16, 185, 129, 0.14)";
            boxAviso.style.border = "1px solid rgba(16, 185, 129, 0.4)";
            boxAviso.style.color = "#34d399";
        } else {
            boxAviso.style.backgroundColor = "rgba(239, 68, 68, 0.14)";
            boxAviso.style.border = "1px solid rgba(239, 68, 68, 0.4)";
            boxAviso.style.color = "#f87171";
        }

        boxAviso.textContent = mensagem;
    }

    document.addEventListener("hidden.bs.modal", function (event) {
        if (event.target && event.target.id === "modalRestaurarBackup") {
            const inputArquivo = document.getElementById("inputArquivoBackup");
            const inputSenha = document.getElementById("inputSenhaConfirmacaoBackup");
            const boxAviso = document.getElementById("feedbackRestauracaoBackup");

            if (inputArquivo) inputArquivo.value = "";
            if (inputSenha) inputSenha.value = "";
            if (boxAviso) boxAviso.remove();
        }
    });

    document.addEventListener("click", async function (event) {
        const btn = event.target.closest("#btnConfirmarRestauracaoBackup");
        if (!btn) return;

        event.preventDefault();

        const url = btn.dataset.url;
        const inputArquivo = document.getElementById("inputArquivoBackup");
        const inputSenha = document.getElementById("inputSenhaConfirmacaoBackup");

        const arquivo = inputArquivo?.files?.[0];
        const senha = (inputSenha?.value || "").trim();

        if (!arquivo) {
            notificarBackup("Selecione um arquivo de backup (.json ou .json.gz).", "Atenção");
            return;
        }

        if (!senha) {
            notificarBackup("Digite sua senha de superusuário para confirmar.", "Atenção");
            inputSenha?.focus();
            return;
        }

        const csrfToken =
            document.querySelector("[name=csrfmiddlewaretoken]")?.value ||
            document.cookie
                .split("; ")
                .find(row => row.startsWith("csrftoken="))
                ?.split("=")[1] ||
            "";

        if (!csrfToken) {
            notificarBackup("Token de segurança não encontrado. Recarregue a página.", "Erro");
            return;
        }

        const formData = new FormData();
        formData.append("arquivo_backup", arquivo);
        formData.append("senha", senha);

        const textoOriginal = btn.innerHTML;

        try {
            btn.disabled = true;
            btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Restaurando...';

            const resposta = await fetch(url, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken
                },
                body: formData
            });

            const resultado = await resposta.json();

            if (!resposta.ok || !resultado.sucesso) {
                notificarBackup(
                    resultado.mensagem || "Não foi possível restaurar o backup.",
                    "Erro"
                );
                return;
            }

            notificarBackup(resultado.mensagem, "Sucesso");

            setTimeout(() => {
                window.location.reload();
            }, 1500);

        } catch (erro) {
            console.error("Erro ao restaurar backup:", erro);
            notificarBackup("Erro de comunicação com o servidor ao restaurar backup.", "Erro");
        } finally {
            btn.disabled = false;
            btn.innerHTML = textoOriginal;
        }
    });


    // =====================================================
    // LOGS RECENTES DO SISTEMA (SUPERUSUÁRIO)
    // =====================================================
    function escaparHtml(texto) {
        const div = document.createElement("div");
        div.textContent = texto ?? "";
        return div.innerHTML;
    }

    function obterClasseBadgeLog(acao) {
        const norm = (acao || "").toLowerCase();
        if (norm.includes("adi")) return "adicao";
        if (norm.includes("excl")) return "exclusao";
        return "alteracao";
    }

    async function carregarLogsSistema(url) {
        const corpoLogs = document.getElementById("corpoLogsSistema");
        if (!corpoLogs) return;

        corpoLogs.innerHTML = `
            <div style="padding: 32px 20px; text-align: center; color: #94a3b8; font-size: 13px;">
                <i class="fa-solid fa-spinner fa-spin me-2"></i> Carregando logs recentes...
            </div>
        `;

        try {
            const resposta = await fetch(url, {
                method: "GET",
                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                }
            });

            const dados = await resposta.json();

            if (!resposta.ok || !dados.sucesso) {
                corpoLogs.innerHTML = `
                    <div style="padding: 28px 20px; text-align: center; color: #f87171; font-size: 13px;">
                        <i class="fa-solid fa-circle-exclamation me-2"></i>
                        ${escaparHtml(dados.mensagem || "Não foi possível carregar os logs.")}
                    </div>
                `;
                return;
            }

            if (!dados.logs || dados.logs.length === 0) {
                corpoLogs.innerHTML = `
                    <div style="padding: 32px 20px; text-align: center; color: #94a3b8; font-size: 13px;">
                        <i class="fa-solid fa-inbox me-2"></i> Nenhum registro de log encontrado.
                    </div>
                `;
                return;
            }

            const itensHtml = dados.logs.map(log => {
                const classeBadge = obterClasseBadgeLog(log.acao);
                return `
                    <div class="item-log-sistema">
                        <div class="item-log-info">
                            <div class="item-log-topo">
                                <span class="badge-log-acao ${classeBadge}">
                                    ${escaparHtml(log.acao)}
                                </span>
                                <span class="item-log-objeto">
                                    ${escaparHtml(log.objeto)}
                                </span>
                            </div>
                            <span class="item-log-detalhe">
                                ${escaparHtml(log.detalhe)}
                            </span>
                        </div>
                        <div class="item-log-meta">
                            <strong>${escaparHtml(log.usuario)}</strong>
                            <span>${escaparHtml(log.data)}</span>
                        </div>
                    </div>
                `;
            }).join("");

            corpoLogs.innerHTML = `<div class="lista-logs-sistema">${itensHtml}</div>`;

        } catch (erro) {
            console.error("Erro ao carregar logs do sistema:", erro);
            corpoLogs.innerHTML = `
                <div style="padding: 28px 20px; text-align: center; color: #f87171; font-size: 13px;">
                    Erro de comunicação ao buscar os logs do sistema.
                </div>
            `;
        }
    }

    document.addEventListener("show.bs.modal", function (event) {
        if (event.target && event.target.id === "modalLogsSistema") {
            const triggerBtn = event.relatedTarget || document.getElementById("btnAbrirLogsSistema");
            const url = triggerBtn?.dataset?.url || "/configuracoes/manutencao/logs/";
            carregarLogsSistema(url);
        }
    });


    // =====================================================
    // MONITORAMENTO DE STATUS DA APLICAÇÃO EM TEMPO REAL
    // =====================================================
    const elStatusAplicacao = document.getElementById("statusAplicacao");

    function atualizarBadgeStatusAplicacao(estado, texto, detalhe = "") {
        if (!elStatusAplicacao) return;

        elStatusAplicacao.classList.remove(
            "config-status-ativo",
            "config-status-inoperante",
            "config-status-instavel"
        );

        const icone = elStatusAplicacao.querySelector("i");
        const spanTexto = elStatusAplicacao.querySelector("span");

        if (estado === "operacional") {
            elStatusAplicacao.classList.add("config-status-ativo");
            if (icone) icone.className = "fa-solid fa-circle";
        } else if (estado === "instavel") {
            elStatusAplicacao.classList.add("config-status-instavel");
            if (icone) icone.className = "fa-solid fa-triangle-exclamation";
        } else {
            elStatusAplicacao.classList.add("config-status-inoperante");
            if (icone) icone.className = "fa-solid fa-circle-xmark";
        }

        if (spanTexto) {
            spanTexto.textContent = texto;
        }
        elStatusAplicacao.title = detalhe || texto;
    }

    async function verificarSaudeAplicacao() {
        if (!elStatusAplicacao) return;

        if (!navigator.onLine) {
            atualizarBadgeStatusAplicacao(
                "inoperante",
                "Inoperante (Sem conexão)",
                "Sem conexão com a internet no navegador."
            );
            return;
        }

        const url = elStatusAplicacao.dataset.url;
        if (!url) return;

        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 5000);

        try {
            const resposta = await fetch(`${url}?_=${Date.now()}`, {
                method: "GET",
                cache: "no-store",
                signal: controller.signal,
                headers: {
                    "X-Requested-With": "XMLHttpRequest"
                }
            });

            clearTimeout(timeoutId);

            if (resposta.ok) {
                const dados = await resposta.json();
                atualizarBadgeStatusAplicacao(
                    "operacional",
                    dados.texto || "Operacional",
                    dados.detalhe
                );
            } else if (resposta.status === 503) {
                const dados = await resposta.json().catch(() => ({}));
                atualizarBadgeStatusAplicacao(
                    "instavel",
                    dados.texto || "Instável",
                    dados.detalhe || "Serviço temporariamente indisponível."
                );
            } else {
                atualizarBadgeStatusAplicacao(
                    "inoperante",
                    `Inoperante (Erro ${resposta.status})`,
                    "O servidor retornou um erro interno."
                );
            }
        } catch (erro) {
            clearTimeout(timeoutId);
            const motivo = erro.name === "AbortError"
                ? "Tempo limite excedido ao contatar o servidor."
                : "Não foi possível conectar ao servidor.";

            atualizarBadgeStatusAplicacao(
                "inoperante",
                "Inoperante",
                motivo
            );
        }
    }

    if (elStatusAplicacao) {
        verificarSaudeAplicacao();
        setInterval(verificarSaudeAplicacao, 15000);

        window.addEventListener("online", verificarSaudeAplicacao);
        window.addEventListener("offline", () => {
            atualizarBadgeStatusAplicacao(
                "inoperante",
                "Inoperante (Sem conexão)",
                "A conexão com a internet foi perdida."
            );
        });
    }


    // =====================================================
    // ABA ASSINATURAS E ESTADO DO PLANO PRO
    // =====================================================
    function aplicarEstadoAssinaturaEncontrado() {
        const ativo = Boolean(window.PlanoPRO?.isAtivo?.());
        const badge = document.getElementById("badgeStatusAssinatura");
        const situacao = document.getElementById("textoSituacaoAssinatura");
        const labelBotao = document.getElementById("labelBotaoAssinaturaConfig");
        const linhaCancelar = document.getElementById("linhaCancelarAssinaturaPro");
        const linhaResetar = document.getElementById("linhaResetarProTeste");

        if (badge) {
            badge.classList.toggle("assinatura-ativa", ativo);
            badge.classList.toggle("assinatura-inativa", !ativo);
            badge.innerHTML = ativo
                ? '<i class="fa-solid fa-circle-check"></i><span>Plano já ativo</span>'
                : '<i class="fa-solid fa-circle-dot"></i><span>Plano não ativo</span>';
        }

        if (situacao) {
            situacao.classList.toggle("situacao-ativa", ativo);
            situacao.classList.toggle("situacao-inativa", !ativo);
            situacao.textContent = ativo ? "Plano já ativo (teste)" : "Não ativo";
        }

        if (labelBotao) {
            labelBotao.textContent = ativo
                ? "Gerenciar assinatura"
                : "Ativar plano PRO (teste)";
        }

        if (linhaCancelar) {
            linhaCancelar.style.display = ativo ? "" : "none";
        }

        if (linhaResetar) {
            linhaResetar.style.display = ativo ? "" : "none";
        }
    }

    function atualizarAbaAssinaturasConfig(comVerificacaoBreve = false) {
        const badge = document.getElementById("badgeStatusAssinatura");

        if (comVerificacaoBreve && badge) {
            badge.classList.remove("assinatura-ativa", "assinatura-inativa");
            badge.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i><span>Verificando...</span>';
            setTimeout(aplicarEstadoAssinaturaEncontrado, 80);
            return;
        }

        aplicarEstadoAssinaturaEncontrado();
    }

    function iniciarAbaAssinaturasConfig() {
        atualizarAbaAssinaturasConfig(true);

        const btnAbrirConfig = document.getElementById("btnAbrirModalProConfig");
        if (btnAbrirConfig && !btnAbrirConfig.dataset.boundPro) {
            btnAbrirConfig.dataset.boundPro = "true";
            btnAbrirConfig.addEventListener("click", function () {
                const modalPro = document.getElementById("modalPlanoPro");
                document.dispatchEvent(new CustomEvent("abrirModalPlanoPro"));

                // Fallback caso o evento não seja escutado em alguma página
                if (modalPro && !modalPro.classList.contains("ativo")) {
                    document.getElementById("btnAbrirModalPro")?.click();
                }
            });
        }

        const btnCancelar = document.getElementById("btnCancelarAssinaturaPro");
        if (btnCancelar && !btnCancelar.dataset.boundPro) {
            btnCancelar.dataset.boundPro = "true";
            btnCancelar.addEventListener("click", async function () {
                const confirmado = typeof confirmarAcao === "function"
                    ? await confirmarAcao(
                        "Deseja realmente cancelar a assinatura PRO? Os recursos exclusivos do plano serão bloqueados novamente.",
                        "Cancelar assinatura"
                    )
                    : window.confirm("Deseja realmente cancelar a assinatura PRO?");

                if (!confirmado) return;

                window.PlanoPRO?.definirAtivo?.(false);
                atualizarAbaAssinaturasConfig(false);

                if (typeof mostrarAlerta === "function") {
                    mostrarAlerta("Assinatura PRO cancelada com sucesso.", "sucesso");
                }
            });
        }

        const btnResetar = document.getElementById("btnResetarProTeste");
        if (btnResetar && !btnResetar.dataset.boundPro) {
            btnResetar.dataset.boundPro = "true";
            btnResetar.addEventListener("click", function () {
                window.PlanoPRO?.definirAtivo?.(false);
                atualizarAbaAssinaturasConfig(false);
            });
        }
    }

    iniciarAbaAssinaturasConfig();

    window.addEventListener("pageshow", function () {
        atualizarAbaAssinaturasConfig(false);
    });

    document.addEventListener("planoProAlterado", function () {
        atualizarAbaAssinaturasConfig(false);
    });

    // =====================================================
// MIGRAÇÃO DE DADOS DO DESKTOP (EXECUÇÃO ÚNICA)
// =====================================================
(function inicializarMigracaoDesktop() {
    const blocoMigrarDesktop = document.getElementById("blocoMigrarDesktop");
    const btnAbrirMigrarDesktop = document.getElementById("btnAbrirMigrarDesktop");
    const modalMigrarEl = document.getElementById("modalMigrarDesktop");
    const formMigrarDesktop = document.getElementById("formMigrarDesktop");
    const inputArquivoDesktop = document.getElementById("inputArquivoDesktop");
    const spanNomeArquivoDesktop = document.getElementById("nomeArquivoDesktopSelecionado");
    const inputSenhaMigrarDesktop = document.getElementById("inputSenhaMigrarDesktop");
    const CHAVE_MIGRACAO_DESKTOP = "migracao_desktop_concluida";

    function marcarMigracaoConcluida() {
        try {
            localStorage.setItem(CHAVE_MIGRACAO_DESKTOP, "true");
        } catch (e) {
            console.warn("Não foi possível acessar o localStorage:", e);
        }
    }

    function jaMigrouDesktop() {
        const estadoServidor = blocoMigrarDesktop?.dataset.jaMigrado === "true";
        let estadoLocal = false;
        try {
            estadoLocal = localStorage.getItem(CHAVE_MIGRACAO_DESKTOP) === "true";
        } catch (e) {
            estadoLocal = false;
        }
        return estadoServidor || estadoLocal;
    }

    function ocultarBotaoMigrarDesktop() {
        const botao =
            btnAbrirMigrarDesktop ||
            document.querySelector('[data-bs-target="#modalMigrarDesktop"]');

        const opcaoCompleta =
            document.getElementById("opcaoMigrarDesktop") ||
            blocoMigrarDesktop?.closest(".config-option") ||
            botao?.closest(".config-option");

        if (opcaoCompleta) {
            opcaoCompleta.style.setProperty("display", "none", "important");
            opcaoCompleta.classList.add("d-none");
        }

        if (blocoMigrarDesktop) {
            blocoMigrarDesktop.style.setProperty("display", "none", "important");
            blocoMigrarDesktop.classList.add("d-none");
        }

        if (botao) {
            botao.style.setProperty("display", "none", "important");
            botao.classList.add("d-none");
            botao.disabled = true;
        }
    }

    function notificarMigracaoDesktop(mensagem, tipo = "Erro") {
        const modalBody = document.querySelector("#modalMigrarDesktop .modal-manutencao-body");
        if (!modalBody) return;

        let boxAviso = document.getElementById("feedbackMigracaoDesktop");
        if (!boxAviso) {
            boxAviso = document.createElement("div");
            boxAviso.id = "feedbackMigracaoDesktop";
            boxAviso.style.marginTop = "14px";
            boxAviso.style.padding = "10px 12px";
            boxAviso.style.borderRadius = "8px";
            boxAviso.style.fontSize = "12.5px";
            boxAviso.style.fontWeight = "500";
            modalBody.appendChild(boxAviso);
        }

        if (tipo === "Sucesso") {
            boxAviso.style.backgroundColor = "rgba(16, 185, 129, 0.14)";
            boxAviso.style.border = "1px solid rgba(16, 185, 129, 0.4)";
            boxAviso.style.color = "#34d399";
        } else {
            boxAviso.style.backgroundColor = "rgba(239, 68, 68, 0.14)";
            boxAviso.style.border = "1px solid rgba(239, 68, 68, 0.4)";
            boxAviso.style.color = "#f87171";
        }

        boxAviso.textContent = mensagem;
    }

    // Se a página voltou com sucesso da migração, marca como concluída de fato
    const msgSucessoTopo = document.querySelector(".config-mensagens .config-mensagem.success");
    if (msgSucessoTopo && msgSucessoTopo.textContent.toLowerCase().includes("migração concluída")) {
        marcarMigracaoConcluida();
    }

    if (jaMigrouDesktop()) {
        ocultarBotaoMigrarDesktop();
    }

    // Se o servidor rejeitou o POST (ex.: senha inválida), reabre o modal e move o erro para dentro dele
    if (modalMigrarEl && modalMigrarEl.dataset.reabrirErro === "true") {
        modalMigrarEl.dataset.reabrirErro = "false";

        const msgErroTopo = document.querySelector(".config-mensagens .config-mensagem.error, .config-mensagens .config-mensagem.danger");
        const textoErro = msgErroTopo?.textContent?.trim();

        const instanciaModal = bootstrap.Modal.getOrCreateInstance(modalMigrarEl);
        instanciaModal.show();

        if (textoErro) {
            notificarMigracaoDesktop(textoErro, "Erro");
            msgErroTopo.remove();
        }
    }

    // Exibe o nome do banco/arquivo escolhido ao selecionar
    inputArquivoDesktop?.addEventListener("change", function () {
        const arquivo = this.files?.[0];
        if (!arquivo) {
            if (spanNomeArquivoDesktop) spanNomeArquivoDesktop.textContent = "Nenhum arquivo selecionado";
            return;
        }

        const nomeLower = arquivo.name.toLowerCase();
        const extensoesValidas = [".db", ".sqlite", ".sqlite3", ".zip"];
        const valida = extensoesValidas.some(ext => nomeLower.endsWith(ext));

        if (!valida) {
            notificarMigracaoDesktop(
                "Escolha um arquivo válido do sistema desktop (.db, .sqlite3 ou .zip).",
                "Atenção"
            );
            this.value = "";
            if (spanNomeArquivoDesktop) spanNomeArquivoDesktop.textContent = "Nenhum arquivo selecionado";
            return;
        }

        document.getElementById("feedbackMigracaoDesktop")?.remove();

        if (spanNomeArquivoDesktop) {
            const tamanhoMb = (arquivo.size / (1024 * 1024)).toFixed(2);
            spanNomeArquivoDesktop.textContent = `${arquivo.name} (${tamanhoMb} MB)`;
        }
    });

    // Limpa campos e avisos ao fechar o modal
    document.addEventListener("hidden.bs.modal", function (event) {
        if (event.target && event.target.id === "modalMigrarDesktop") {
            if (inputArquivoDesktop) inputArquivoDesktop.value = "";
            if (inputSenhaMigrarDesktop) inputSenhaMigrarDesktop.value = "";
            if (spanNomeArquivoDesktop) spanNomeArquivoDesktop.textContent = "Nenhum arquivo selecionado";
            document.getElementById("feedbackMigracaoDesktop")?.remove();
        }
    });

    // Valida antes do envio do formulário
    formMigrarDesktop?.addEventListener("submit", async function (event) {
        event.preventDefault();

        if (jaMigrouDesktop()) {
            ocultarBotaoMigrarDesktop();
            notificarMigracaoDesktop("A migração do sistema desktop já foi realizada.", "Atenção");
            return;
        }

        const arquivo = inputArquivoDesktop?.files?.[0];
        const senha = (inputSenhaMigrarDesktop?.value || "").trim();

        if (!arquivo) {
            notificarMigracaoDesktop("Selecione o arquivo do banco de dados (.db, .sqlite3 ou .zip).", "Atenção");
            return;
        }

        if (!senha) {
            notificarMigracaoDesktop("Confirme sua senha de superusuário para continuar.", "Atenção");
            inputSenhaMigrarDesktop?.focus();
            return;
        }

        const url = formMigrarDesktop.getAttribute("action");
        if (!url) return;

        const btnSubmit = formMigrarDesktop.querySelector('button[type="submit"]');
        const textoOriginal = btnSubmit?.innerHTML;
        const csrfToken =
            document.querySelector("[name=csrfmiddlewaretoken]")?.value ||
            document.cookie
                .split("; ")
                .find(row => row.startsWith("csrftoken="))
                ?.split("=")[1] ||
            "";

        const formData = new FormData(formMigrarDesktop);

        try {
            if (btnSubmit) {
                btnSubmit.disabled = true;
                btnSubmit.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Migrando...';
            }

            const resp = await fetch(url, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken,
                    "X-Requested-With": "XMLHttpRequest",
                    "Accept": "application/json"
                },
                body: formData
            });

            const dados = await resp.json().catch(() => null);

            if (!dados) {
                notificarMigracaoDesktop("Resposta inesperada do servidor ao validar a migração.", "Erro");
                return;
            }

            if (!resp.ok || !dados.sucesso) {
                notificarMigracaoDesktop(dados.mensagem || "Não foi possível concluir a migração.", "Erro");
                return;
            }

            marcarMigracaoConcluida();
            ocultarBotaoMigrarDesktop();
            notificarMigracaoDesktop(dados.mensagem || "Migração concluída com sucesso!", "Sucesso");

            const instanciaModal = modalMigrarEl ? bootstrap.Modal.getInstance(modalMigrarEl) : null;
            setTimeout(() => {
                instanciaModal?.hide();
                window.location.reload();
            }, 1200);
        } catch (erro) {
            console.error("Erro na migração do desktop:", erro);
            notificarMigracaoDesktop("Erro de comunicação com o servidor ao migrar os dados.", "Erro");
        } finally {
            if (btnSubmit) {
                btnSubmit.disabled = false;
                if (textoOriginal) btnSubmit.innerHTML = textoOriginal;
            }
        }
    });
})();

    // =====================================================
    // INICIALIZAÇÃO
    // =====================================================

    atualizarStatus(false);

});