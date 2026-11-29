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
    // INICIALIZAÇÃO
    // =====================================================

    atualizarStatus(false);

});