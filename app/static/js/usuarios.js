document.addEventListener("DOMContentLoaded", function () {

    /* =========================================
    PREFERÊNCIAS DO USUÁRIO
    ========================================= */

    function obterPreferencia(id, valorPadrao = true) {
        const elemento = document.getElementById(id);

        if (!elemento) return valorPadrao;

        try {
            return JSON.parse(elemento.textContent);
        } catch (erro) {
            console.error(`Erro ao carregar preferência ${id}:`, erro);
            return valorPadrao;
        }
    }

    const confirmarExclusaoAtiva = obterPreferencia(
        "preferencia-confirmar-exclusao"
    );

    const confirmarSaidaUsuarioAtiva = obterPreferencia(
        "preferencia-confirmar-saida-usuario"
    );

    console.log(
        "Preferência Confirmar Exclusões:",
        confirmarExclusaoAtiva
    );

    console.log(
        "Preferência Confirmar Saída de Usuários:",
        confirmarSaidaUsuarioAtiva
    );


    /* =========================================
1. ELEMENTOS PRINCIPAIS DO DOM
    ========================================= */
    const btnGerarSaida = document.getElementById("btnGerarSaida");
    const modalSaidaEl = document.getElementById("modalConfirmarSaida");
    const modalSaida = modalSaidaEl ? bootstrap.Modal.getOrCreateInstance(modalSaidaEl) : null;
    const nomeUsuarioSaidaModal = document.getElementById("nomeUsuarioSaidaModal");
    const btnConfirmarSaidaDefinitiva = document.getElementById("btnConfirmarSaidaDefinitiva");

    const btnAtualizarAtivos = document.getElementById("btnAtualizarAtivos");
    const btnAtualizarInativos = document.getElementById("btnAtualizarInativos");
    const tbodyAtivos = document.getElementById("tbodyUsuariosAtivos");
    const tbodyInativos = document.getElementById("tbodyUsuariosInativos");
    const btnLimparTabelas = document.getElementById("btnLimparTabelas");

    // Modal de Histórico e Ferramentas da Toolbar
    const btnAbrirHistorico = document.getElementById("btnAbrirHistorico");
    const btnAtualizarHistorico = document.getElementById("btnAtualizarHistorico");
    const btnApagarHistorico = document.getElementById("btnApagarHistorico");
    const modalHistoricoEl = document.getElementById("modalHistoricoUsuarios");
    const modalHistorico = modalHistoricoEl ? bootstrap.Modal.getOrCreateInstance(modalHistoricoEl) : null;

    // Modal de Confirmação de Exclusão do Histórico
    const modalApagarHistEl = document.getElementById("modalConfirmarApagarHistorico");
    const modalApagarHist = modalApagarHistEl
        ? bootstrap.Modal.getOrCreateInstance(
            modalApagarHistEl,
            { backdrop: false }
        )
        : null;
    const btnConfirmarApagarHistoricoDefinitivo = document.getElementById("btnConfirmarApagarHistoricoDefinitivo");
    const qtdHistoricoApagarModal = document.getElementById("qtdHistoricoApagarModal");

    const checkAllHistorico = document.getElementById("checkAllHistorico");
    const tbodyHistorico = document.getElementById("tbodyHistoricoUsuarios");
    const contadorSelecionados = document.getElementById("contadorSelecionadosHistorico");

    /* =========================================
       EXPORTAÇÃO DE HISTÓRICO (CSV, EXCEL, PDF)
    ========================================= */
    const btnExportarCsvHistorico = document.getElementById("btnExportarCsvHistorico");
    const btnExportarExcelHistorico = document.getElementById("btnExportarExcelHistorico");
    const btnExportarPdfHistorico = document.getElementById("btnExportarPdfHistorico");

    /* =========================================
       PAUSAR E ATIVAR GRAVAÇÃO DO HISTÓRICO
    ========================================= */
    const btnAbrirModalPausa = document.getElementById("btnPausarHistorico");
    const modalPausaEl = document.getElementById("modalStatusPausaHistorico");
    const modalPausa = modalPausaEl ? bootstrap.Modal.getOrCreateInstance(modalPausaEl) : null;
    const btnSimAtivarHistorico = document.getElementById("btnSimAtivarHistorico");
    const btnNaoPausarHistorico = document.getElementById("btnNaoPausarHistorico");
    const badgeStatusPausaAtual = document.getElementById("badgeStatusPausaAtual");

    /* =========================================
       ORDENAÇÃO DO HISTÓRICO
    ========================================= */
    const btnAbrirModalOrdenar = document.getElementById("btnOrdenarHistorico");
    const modalOrdenarEl = document.getElementById("modalOrdenarHistoricoUsuarios");
    const modalOrdenar = modalOrdenarEl ? bootstrap.Modal.getOrCreateInstance(modalOrdenarEl) : null;
    const btnExecutarOrdenacaoHistorico = document.getElementById("btnExecutarOrdenacaoHistorico");
    const tipoOrdenacaoHistorico = document.getElementById("tipoOrdenacaoHistorico");

    /* =========================================
       FILTRAGEM DO HISTÓRICO (DATA E HORA)
    ========================================= */
    const btnAbrirModalFiltro = document.getElementById("btnFiltrarHistorico");
    const modalFiltroEl = document.getElementById("modalFiltrarHistoricoUsuarios");
    const modalFiltro = modalFiltroEl ? bootstrap.Modal.getOrCreateInstance(modalFiltroEl) : null;
    const inputFiltroData = document.getElementById("filtroDataHistorico");
    const btnAplicarFiltro = document.getElementById("btnAplicarFiltroHistorico");

    // Elementos de Pesquisa - Ativos
    const inputPesquisaAtivos = document.getElementById("inputPesquisaAtivos");
    const btnPesquisarAtivos = document.getElementById("btnPesquisarAtivos");

    // Elementos de Pesquisa - Inativos
    const inputPesquisaInativos = document.getElementById("inputPesquisaInativos");
    const btnPesquisarInativos = document.getElementById("btnPesquisarInativos");

    /* =========================================
       EXPORTAÇÃO DE USUÁRIOS (EXCEL - MODAL)
    ========================================= */
    const btnAbrirModalExportarExcel = document.getElementById("btnAbrirModalExportarExcel");
    const modalEscolhaExportarExcelEl = document.getElementById("modalEscolhaExportarExcel");
    const modalEscolhaExportarExcel = modalEscolhaExportarExcelEl ? bootstrap.Modal.getOrCreateInstance(modalEscolhaExportarExcelEl) : null;
    const btnConfirmarExportarExcelUsuarios = document.getElementById("btnConfirmarExportarExcelUsuarios");
    const tipoExportacaoExcel = document.getElementById("tipoExportacaoExcel");

    /* =========================================
       EXPORTAÇÃO DE USUÁRIOS (PDF - MODAL)
    ========================================= */
    const btnAbrirModalExportarPdf = document.getElementById("btnAbrirModalExportarPdf");
    const modalEscolhaExportarPdfEl = document.getElementById("modalEscolhaExportarPdf");
    const modalEscolhaExportarPdf = modalEscolhaExportarPdfEl ? bootstrap.Modal.getOrCreateInstance(modalEscolhaExportarPdfEl) : null;
    const btnConfirmarExportarPdfUsuarios = document.getElementById("btnConfirmarExportarPdfUsuarios");
    const tipoExportacaoPdf = document.getElementById("tipoExportacaoPdf");

    // Variáveis de Controle de Estado
    let linhaAtivaSelecionada = null;
    let identificadorPendenteSaida = null;
    let processandoSaidaUsuario = false;
    let ordemHistoricoAtual = "desc";
    let filtroDataAtual = "";

    /* =========================================
2. FUNÇÕES DE FORMATAÇÃO E MÁSCARAS
    ========================================= */
    function somenteNumeros(valor) {
        return (valor || "").replace(/\D/g, "");
    }

    function formatarCPF(valor) {
        valor = somenteNumeros(valor);
        if (valor.length === 11) {
            return valor.replace(/^(\d{3})(\d{3})(\d{3})(\d{2})$/, "$1.$2.$3-$4");
        }
        return valor;
    }

    function formatarCNPJ(valor) {
        valor = somenteNumeros(valor);
        if (valor.length === 14) {
            return valor.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, "$1.$2.$3/$4-$5");
        }
        return valor;
    }

    function formatarRG(valor) {
        valor = somenteNumeros(valor);
        if (valor.length === 9) {
            return valor.replace(/^(\d{2})(\d{3})(\d{3})(\d{1})$/, "$1.$2.$3-$4");
        }
        return valor;
    }

    function formatarCEP(valor) {
        valor = somenteNumeros(valor);
        if (valor.length === 8) {
            return valor.replace(/^(\d{5})(\d{3})$/, "$1-$2");
        }
        return valor;
    }

    function formatarTelefone(valor) {
        valor = somenteNumeros(valor);
        if (valor.length === 11) {
            return valor.replace(/^(\d{2})(\d{5})(\d{4})$/, "($1) $2-$3");
        }
        if (valor.length === 10) {
            return valor.replace(/^(\d{2})(\d{4})(\d{4})$/, "($1) $2-$3");
        }
        return valor;
    }

    function aplicarFormatacoesTabela() {
        document.querySelectorAll(".tabela-cpf").forEach(el => el.textContent = formatarCPF(el.textContent));
        document.querySelectorAll(".tabela-cnpj").forEach(el => el.textContent = formatarCNPJ(el.textContent));
        document.querySelectorAll(".tabela-rg").forEach(el => el.textContent = formatarRG(el.textContent));
        document.querySelectorAll(".tabela-cep").forEach(el => el.textContent = formatarCEP(el.textContent));
        document.querySelectorAll(".tabela-telefone").forEach(el => el.textContent = formatarTelefone(el.textContent));
    }

    aplicarFormatacoesTabela();

    if (inputFiltroData) {
        inputFiltroData.addEventListener("input", function (e) {
            let v = e.target.value.replace(/\D/g, "");
            if (v.length > 8) v = v.substring(0, 8);

            if (v.length > 4) {
                v = v.replace(/^(\d{2})(\d{2})(\d{0,4})/, "$1/$2/$3");
            } else if (v.length > 2) {
                v = v.replace(/^(\d{2})(\d{0,2})/, "$1/$2");
            }

            e.target.value = v;
        });
    }

    /* =========================================
3. TOKEN CSRF (DJANGO)
    ========================================= */
    function getCSRFToken() {
        const cookies = document.cookie.split(";");

        for (const cookie of cookies) {
            const [nome, valor] = cookie.trim().split("=");

            if (nome === "csrftoken") {
                return decodeURIComponent(valor);
            }
        }

        return document.querySelector("[name=csrfmiddlewaretoken]")?.value || "";
    }

    /* =========================================
4. ATUALIZAÇÃO ASSÍNCRONA DAS TABELAS (AJAX)
    ========================================= */
    async function atualizarTabela(tipo, botao, tbody, silencioso = false) {
        if (!tbody) return;

        const icone = botao ? botao.querySelector("i") : null;

        try {
            if (botao) botao.disabled = true;
            if (icone) icone.classList.add("fa-spin");

            const resposta = await fetch(`/usuarios/atualizar-status/?tipo=${tipo}`);

            if (!resposta.ok) {
                throw new Error(`Erro HTTP: ${resposta.status}`);
            }

            const dados = await resposta.json();

            if (dados.sucesso) {
                tbody.innerHTML = dados.html;

                const linhasVazias = tbody.querySelectorAll(".linha-vazia");

                if (linhasVazias.length > 0 && tipo === "ativos") {
                    desmarcarLinhaAtiva();
                }

                aplicarFormatacoesTabela();

                if (tipo === "ativos" && inputPesquisaAtivos?.value.trim()) {
                    filtrarTabela(tbodyAtivos, inputPesquisaAtivos.value, 21, "ativo");
                } else if (tipo === "inativos" && inputPesquisaInativos?.value.trim()) {
                    filtrarTabela(tbodyInativos, inputPesquisaInativos.value, 22, "inativo");
                }

                if (!silencioso && typeof mostrarAlerta === "function") {
                    const nomeTabela = tipo === "ativos" ? "ativos" : "inativos";
                    mostrarAlerta(`Tabela de usuários ${nomeTabela} atualizada com sucesso!`, "sucesso");
                }
            } else {
                throw new Error(dados.mensagem || "Erro ao processar dados da tabela.");
            }

        } catch (erro) {
            console.error(`Erro ao atualizar tabela de ${tipo}:`, erro);

            if (!silencioso && typeof mostrarAlerta === "function") {
                mostrarAlerta(`Não foi possível atualizar a tabela de usuários ${tipo}.`, "erro");
            }

        } finally {
            if (botao) botao.disabled = false;
            if (icone) icone.classList.remove("fa-spin");
        }
    }

    if (btnAtualizarAtivos) {
        btnAtualizarAtivos.addEventListener("click", () => {
            atualizarTabela("ativos", btnAtualizarAtivos, tbodyAtivos, false);
        });
    }

    if (btnAtualizarInativos) {
        btnAtualizarInativos.addEventListener("click", () => {
            atualizarTabela("inativos", btnAtualizarInativos, tbodyInativos, false);
        });
    }

    /* =========================================
5. SELEÇÃO DE LINHAS (TABELA ATIVOS)
    ========================================= */
    function desmarcarLinhaAtiva() {
        if (tbodyAtivos) {
            tbodyAtivos.querySelectorAll("tr").forEach(tr => {
                tr.classList.remove("linha-selecionada");
                const checkbox = tr.querySelector("input[type='checkbox']");
                if (checkbox) checkbox.checked = false;
            });
        }

        linhaAtivaSelecionada = null;
    }

    if (tbodyAtivos) {
        tbodyAtivos.addEventListener("click", function (e) {
            if (processandoSaidaUsuario) return;
            if (e.target.closest(".linha-vazia, .linha-sem-busca")) return;

            const linha = e.target.closest("tr[data-usuario-id]") || e.target.closest("tr");
            if (!linha || !tbodyAtivos.contains(linha)) return;

            if (linha.classList.contains("linha-selecionada")) {
                desmarcarLinhaAtiva();
                return;
            }

            desmarcarLinhaAtiva();

            linha.classList.add("linha-selecionada");
            const checkbox = linha.querySelector("input[type='checkbox']");
            if (checkbox) checkbox.checked = true;

            linhaAtivaSelecionada = linha;
        });
    }


    /* =========================================
6. FLUXO: GERAR SAÍDA DE USUÁRIO
    ========================================= */
    function obterIdentificadorUsuarioLinha(linha) {
        if (!linha) return null;

        const idAttr = (
            linha.getAttribute("data-usuario-id")
            || linha.dataset?.usuarioId
            || ""
        ).trim();

        if (idAttr) {
            return { tipo: "id", valor: idAttr };
        }

        const usernameTexto = linha.querySelector("td:nth-child(2)")?.textContent.trim();
        if (usernameTexto) {
            return { tipo: "username", valor: usernameTexto };
        }

        return null;
    }

    function limparBackdropModalSaida() {
        if (!document.querySelector(".modal.show")) {
            document.body.classList.remove("modal-open");
            document.body.style.removeProperty("overflow");
            document.body.style.removeProperty("padding-right");
            document.querySelectorAll(".modal-backdrop").forEach(el => el.remove());
        }
    }

    function fecharModalSaidaLimpo() {
        if (!modalSaidaEl) {
            limparBackdropModalSaida();
            return;
        }

        const instancia = bootstrap.Modal.getOrCreateInstance(modalSaidaEl);

        const aoOcultar = function () {
            modalSaidaEl.removeEventListener("hidden.bs.modal", aoOcultar);
            limparBackdropModalSaida();
        };

        modalSaidaEl.addEventListener("hidden.bs.modal", aoOcultar);
        instancia.hide();

        setTimeout(() => {
            modalSaidaEl.removeEventListener("hidden.bs.modal", aoOcultar);
            limparBackdropModalSaida();
        }, 400);
    }

    if (modalSaidaEl) {
        modalSaidaEl.addEventListener("hidden.bs.modal", function () {
            limparBackdropModalSaida();
            if (!processandoSaidaUsuario) {
                identificadorPendenteSaida = null;
                if (btnConfirmarSaidaDefinitiva) {
                    btnConfirmarSaidaDefinitiva.disabled = false;
                }
            }
        });
    }

    // Clique no botão de gerar saída
    if (btnGerarSaida) {
        btnGerarSaida.addEventListener("click", async function () {
            if (processandoSaidaUsuario) return;

            const temLinhaVazia =
                tbodyAtivos?.querySelectorAll(".linha-vazia").length > 0;

            if (temLinhaVazia || !linhaAtivaSelecionada) {
                if (typeof mostrarAlerta === "function") {
                    mostrarAlerta(
                        "Selecione um usuário para gerar a saída.",
                        "erro"
                    );
                } else {
                    alert("Selecione um usuário ativo na tabela.");
                }
                return;
            }

            const identificador = obterIdentificadorUsuarioLinha(linhaAtivaSelecionada);
            if (!identificador) return;

            identificadorPendenteSaida = identificador;

            const nomeUsuario =
                linhaAtivaSelecionada.querySelector("td:nth-child(2)")?.textContent.trim()
                || linhaAtivaSelecionada.querySelector("td:first-child")?.textContent.trim();

            if (nomeUsuarioSaidaModal) {
                nomeUsuarioSaidaModal.textContent = nomeUsuario;
            }

            if (btnConfirmarSaidaDefinitiva) {
                btnConfirmarSaidaDefinitiva.disabled = false;
            }

            // Preferência desativada: executa diretamente
            if (!confirmarSaidaUsuarioAtiva) {
                console.log(
                    "Confirmação de saída desativada. Executando diretamente."
                );

                await executarSaidaUsuario(identificador);
                return;
            }

            // Preferência ativada: abre o modal
            if (modalSaidaEl) {
                bootstrap.Modal.getOrCreateInstance(modalSaidaEl).show();
            }
        });
    }


    // CONFIRMAÇÃO DEFINITIVA DA SAÍDA
    if (btnConfirmarSaidaDefinitiva) {
        btnConfirmarSaidaDefinitiva.addEventListener("click", async function (e) {
            e.preventDefault();
            e.stopPropagation();

            if (processandoSaidaUsuario) return;

            const identificadorAlvo =
                identificadorPendenteSaida
                || obterIdentificadorUsuarioLinha(linhaAtivaSelecionada);

            if (!identificadorAlvo) return;

            await executarSaidaUsuario(identificadorAlvo);
        });
    }

    // EXECUTAR SAÍDA DO USUÁRIO
    async function executarSaidaUsuario(identificador) {
        const info =
            typeof identificador === "object" && identificador !== null
                ? identificador
                : (identificador ? { tipo: "id", valor: identificador } : null);

        if (!info || !info.valor || processandoSaidaUsuario) return;

        processandoSaidaUsuario = true;
        const csrfToken = getCSRFToken();

        const urlSaida =
            info.tipo === "id"
                ? `/usuarios/gerar-saida/${encodeURIComponent(info.valor)}/`
                : `/usuarios/gerar-saida/?username=${encodeURIComponent(info.valor)}`;

        try {
            if (btnGerarSaida) {
                btnGerarSaida.disabled = true;
            }

            if (btnConfirmarSaidaDefinitiva) {
                btnConfirmarSaidaDefinitiva.disabled = true;
            }

            const resposta = await fetch(urlSaida, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken,
                    "Content-Type": "application/json"
                }
            });

            const textoResposta = await resposta.text();

            let dados;

            try {
                dados = JSON.parse(textoResposta);
            } catch (erro) {
                console.error("Servidor não respondeu com JSON:", textoResposta);
                throw new Error("Erro interno no servidor ao processar saída.");
            }

            if (!resposta.ok || !dados.sucesso) {
                throw new Error(
                    dados.mensagem || "Erro ao gerar saída do usuário."
                );
            }

            identificadorPendenteSaida = null;
            desmarcarLinhaAtiva();
            fecharModalSaidaLimpo();

            if (typeof mostrarAlerta === "function") {
                mostrarAlerta(dados.mensagem, "sucesso");
            }

            await atualizarTabela(
                "ativos",
                btnAtualizarAtivos,
                tbodyAtivos,
                true
            );

            await atualizarTabela(
                "inativos",
                btnAtualizarInativos,
                tbodyInativos,
                true
            );

        } catch (erro) {

            console.error("Erro na requisição de saída:", erro);

            if (typeof mostrarAlerta === "function") {
                mostrarAlerta(erro.message, "erro");
            } else {
                alert(erro.message);
            }

        } finally {

            processandoSaidaUsuario = false;

            if (btnGerarSaida) {
                btnGerarSaida.disabled = false;
            }

            if (btnConfirmarSaidaDefinitiva) {
                btnConfirmarSaidaDefinitiva.disabled = false;
            }

        }
    }

    /* =========================================
7. CARREGAMENTO E ATUALIZAÇÃO DO HISTÓRICO
    ========================================= */
    function gerarBadgeAcaoUsuario(acao) {
        const acaoNormalizada = (acao || "").toUpperCase();

        if (
            acaoNormalizada.includes("SAÍDA") ||
            acaoNormalizada.includes("SAIDA") ||
            acaoNormalizada.includes("INATIV")
        ) {
            return `
                <span class="badge-historico-usuario badge-historico-usuario-saida">${acao}</span>
            `;
        }

        if (
            acaoNormalizada.includes("ESTORNO") ||
            acaoNormalizada.includes("ATIV") ||
            acaoNormalizada.includes("REATIV")
        ) {
            return `
                <span class="badge-historico-usuario badge-historico-usuario-estorno">${acao}</span>
            `;
        }

        if (
            acaoNormalizada.includes("CADASTRO") ||
            acaoNormalizada.includes("CRIA")
        ) {
            return `
                <span class="badge-historico-usuario badge-historico-usuario-cadastro">${acao}</span>
            `;
        }

        if (
            acaoNormalizada.includes("EDIÇÃO") ||
            acaoNormalizada.includes("EDICAO") ||
            acaoNormalizada.includes("ALTERA")
        ) {
            return `
                <span class="badge-historico-usuario badge-historico-usuario-edicao">${acao}</span>
            `;
        }

        return `
            <span class="badge-historico-usuario badge-historico-usuario-padrao">${acao}</span>
        `;
    }

    async function carregarHistoricoUsuarios(
        silencioso = false,
        ordem = ordemHistoricoAtual,
        data = filtroDataAtual
    ) {
        if (!tbodyHistorico) return;

        ordemHistoricoAtual = ordem;
        filtroDataAtual = data;

        const iconeAtualizar = btnAtualizarHistorico?.querySelector("i");

        try {
            if (btnAtualizarHistorico) {
                btnAtualizarHistorico.disabled = true;
            }

            if (iconeAtualizar) {
                iconeAtualizar.classList.add("fa-spin");
            }

            let url = `/usuarios/historico/listar/?ordem=${ordemHistoricoAtual}`;

            if (filtroDataAtual) {
                url += `&data=${encodeURIComponent(filtroDataAtual)}`;
            }

            const resposta = await fetch(url);
            const dados = await resposta.json();

            if (!resposta.ok || !dados.sucesso) {
                if (typeof mostrarAlerta === "function") {
                    mostrarAlerta(
                        dados.mensagem || "Não foi possível carregar o histórico.",
                        "erro"
                    );
                }

                return;
            }

            tbodyHistorico.innerHTML = dados.html || "";

            // Reinicia a seleção após recarregar a tabela.
            if (checkAllHistorico) {
                checkAllHistorico.checked = false;
                checkAllHistorico.indeterminate = false;
            }

            atualizarContadorHistorico();

            if (!silencioso && typeof mostrarAlerta === "function") {
                mostrarAlerta(
                    "Histórico de atividades atualizado com sucesso!",
                    "sucesso"
                );
            }

        } catch (erro) {
            console.error("Erro ao carregar histórico:", erro);

            if (typeof mostrarAlerta === "function") {
                mostrarAlerta(
                    "Não foi possível atualizar o histórico de atividades.",
                    "erro"
                );
            }

        } finally {
            if (btnAtualizarHistorico) {
                btnAtualizarHistorico.disabled = false;
            }

            if (iconeAtualizar) {
                iconeAtualizar.classList.remove("fa-spin");
            }
        }
    }

    if (btnAbrirHistorico && modalHistorico) {
        btnAbrirHistorico.addEventListener("click", function () {
            modalHistorico.show();
            carregarHistoricoUsuarios(true);
        });
    }

    if (btnAtualizarHistorico) {
        btnAtualizarHistorico.addEventListener("click", function () {
            carregarHistoricoUsuarios(false);
        });
    }

    /* =========================================
8. SELEÇÃO DE ITENS (LINHA E CHECKBOX)
    ========================================= */

    function obterCheckboxesHistorico() {
        if (!tbodyHistorico) return [];

        return Array.from(
            tbodyHistorico.querySelectorAll(".check-item-historico")
        );
    }

    function atualizarContadorHistorico() {
        if (!contadorSelecionados) return;

        const checkboxes = obterCheckboxesHistorico();
        const selecionados = checkboxes.filter(cb => cb.checked).length;

        contadorSelecionados.textContent =
            `${selecionados} item${selecionados === 1 ? "" : "s"} selecionado${selecionados === 1 ? "" : "s"}`;

        sincronizarCheckMaster();
    }

    /* =========================================
       SINCRONIZAR CHECKBOX MASTER
    ========================================= */
    function sincronizarCheckMaster() {
        if (!checkAllHistorico) return;

        const checkboxes = obterCheckboxesHistorico();
        const total = checkboxes.length;
        const selecionados = checkboxes.filter(cb => cb.checked).length;

        checkAllHistorico.checked =
            total > 0 && selecionados === total;

        checkAllHistorico.indeterminate =
            selecionados > 0 && selecionados < total;
    }

    /* =========================================
       DESMARCAR TODAS AS LINHAS
       MANTIDA CONFORME O CÓDIGO ORIGINAL
    ========================================= */
    function desmarcarTodasLinhasHistorico() {
        if (!tbodyHistorico) return;

        tbodyHistorico.querySelectorAll("tr.linha-item-historico").forEach(tr => {
            tr.classList.remove("linha-selecionada");

            const checkbox = tr.querySelector(".check-item-historico");

            if (checkbox) {
                checkbox.checked = false;
            }
        });

        if (checkAllHistorico) {
            checkAllHistorico.checked = false;
            checkAllHistorico.indeterminate = false;
        }

        atualizarContadorHistorico();
    }

    /* =========================================
       CHECKBOX MASTER: MARCAR OU DESMARCAR TODOS
    ========================================= */
    if (checkAllHistorico) {
        checkAllHistorico.addEventListener("change", function () {
            const marcarTodos = checkAllHistorico.checked;

            obterCheckboxesHistorico().forEach(checkbox => {
                checkbox.checked = marcarTodos;

                const linha = checkbox.closest("tr");
                if (linha) {
                    linha.classList.toggle(
                        "linha-selecionada",
                        marcarTodos
                    );
                }
            });

            checkAllHistorico.indeterminate = false;
            atualizarContadorHistorico();
        });
    }

    /* =========================================
       EVENTOS DOS CHECKBOXES E DAS LINHAS
    ========================================= */
    if (tbodyHistorico) {
        tbodyHistorico.addEventListener("change", function (e) {
            if (!e.target.matches(".check-item-historico")) return;

            const checkbox = e.target;
            const linha = checkbox.closest("tr");

            if (linha) {
                linha.classList.toggle(
                    "linha-selecionada",
                    checkbox.checked
                );
            }

            atualizarContadorHistorico();
        });

        tbodyHistorico.addEventListener("click", function (e) {
            // O checkbox individual é tratado pelo evento change.
            if (e.target.closest(".check-item-historico")) return;

            // Não alterar a seleção ao clicar em controles ou links.
            if (e.target.closest("button, a, input, label, select")) return;

            const linha = e.target.closest("tr.linha-item-historico");
            if (!linha || !tbodyHistorico.contains(linha)) return;

            const checkbox = linha.querySelector(".check-item-historico");
            if (!checkbox) return;

            checkbox.checked = !checkbox.checked;

            linha.classList.toggle(
                "linha-selecionada",
                checkbox.checked
            );

            atualizarContadorHistorico();
        });
    }

    /* =========================================
9. APAGAR HISTÓRICO SELECIONADO
    ========================================= */

    // BOTÃO APAGAR HISTÓRICO
    if (btnApagarHistorico) {

        btnApagarHistorico.addEventListener("click", async function (e) {

            e.preventDefault();
            e.stopPropagation();

            const ids = obterIdsHistoricoSelecionados();

            if (ids.length === 0) {
                if (typeof mostrarAlerta === "function") {
                    mostrarAlerta(
                        "Selecione pelo menos um registro para apagar.",
                        "erro"
                    );
                } else {
                    alert("Selecione pelo menos um registro para apagar.");
                }

                return;
            }

            // Preferência desativada: apaga diretamente
            if (!confirmarExclusaoAtiva) {

                console.log(
                    "Confirmação de exclusão desativada. Executando exclusão diretamente."
                );

                await executarExclusaoHistoricoUsuarios(ids);
                return;
            }

            // Atualiza a quantidade no modal
            if (qtdHistoricoApagarModal) {
                qtdHistoricoApagarModal.textContent =
                    `${ids.length} item${ids.length === 1 ? "" : "s"}`;
            }

            const modalElemento = document.getElementById(
                "modalConfirmarApagarHistorico"
            );

            if (!modalElemento) {
                console.error("Modal de exclusão do histórico não encontrado.");
                return;
            }

            // Cria backdrop exclusivo
            if (!document.querySelector(".backdrop-apagar-historico")) {
                const backdrop = document.createElement("div");
                backdrop.className = "backdrop-apagar-historico";
                document.body.appendChild(backdrop);
            }

            // Abre o modal de confirmação
            const modal = bootstrap.Modal.getOrCreateInstance(
                modalElemento,
                { backdrop: false }
            );

            modal.show();

        });

    }

    /* =========================================
    REMOVER BACKDROP AO FECHAR O MODAL
    ========================================= */
    const modalApagarHistoricoElemento = document.getElementById(
        "modalConfirmarApagarHistorico"
    );

    if (modalApagarHistoricoElemento) {
        modalApagarHistoricoElemento.addEventListener(
            "hidden.bs.modal",
            function () {
                document
                    .querySelector(".backdrop-apagar-historico")
                    ?.remove();
            }
        );
    }

    // CONFIRMAÇÃO DEFINITIVA DA EXCLUSÃO
    if (btnConfirmarApagarHistoricoDefinitivo) {

        btnConfirmarApagarHistoricoDefinitivo.addEventListener(
            "click",
            async function () {

                const ids = obterIdsHistoricoSelecionados();

                if (ids.length === 0) return;

                await executarExclusaoHistoricoUsuarios(ids);

            }
        );

    }

    // EXECUTAR EXCLUSÃO DO HISTÓRICO
    async function executarExclusaoHistoricoUsuarios(ids) {

        const csrfToken = getCSRFToken();

        try {

            if (btnApagarHistorico) {
                btnApagarHistorico.disabled = true;
            }

            if (btnConfirmarApagarHistoricoDefinitivo) {
                btnConfirmarApagarHistoricoDefinitivo.disabled = true;
            }

            const resposta = await fetch("/usuarios/historico/apagar/", {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken,
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ ids: ids })
            });

            const texto = await resposta.text();

            let dados;

            try {
                dados = JSON.parse(texto);
            } catch (erro) {
                console.error("Resposta inválida ao apagar histórico:", texto);
                throw new Error("Erro no servidor ao processar exclusão.");
            }

            if (!resposta.ok || !dados.sucesso) {
                throw new Error(
                    dados.mensagem || "Erro ao apagar histórico."
                );
            }

            // Fecha o modal, caso esteja aberto
            if (modalApagarHist) {
                modalApagarHist.hide();
            }

            // Remove o backdrop personalizado
            document
                .querySelector(".backdrop-apagar-historico")
                ?.remove();

            if (typeof mostrarAlerta === "function") {
                mostrarAlerta(dados.mensagem, "sucesso");
            }

            // Atualiza o histórico
            await carregarHistoricoUsuarios(true);

        } catch (erro) {

            console.error("Erro ao apagar histórico:", erro);

            if (typeof mostrarAlerta === "function") {
                mostrarAlerta(erro.message, "erro");
            } else {
                alert(erro.message);
            }

        } finally {

            if (btnApagarHistorico) {
                btnApagarHistorico.disabled = false;
            }

            if (btnConfirmarApagarHistoricoDefinitivo) {
                btnConfirmarApagarHistoricoDefinitivo.disabled = false;
            }

        }

    }

    /* =========================================
10. EXPORTAÇÃO DE DADOS (CSV, EXCEL, PDF)
    ========================================= */
    function obterIdsHistoricoSelecionados() {
        if (!tbodyHistorico) return [];

        const selecionados = tbodyHistorico.querySelectorAll(
            ".check-item-historico:checked"
        );

        return Array.from(selecionados).map(cb => cb.value);
    }

    function executarDownloadHistorico(urlBase) {
        const ids = obterIdsHistoricoSelecionados();
        let urlFinal = urlBase;

        if (ids.length > 0) {
            urlFinal += `?ids=${ids.join(",")}`;
        }

        const link = document.createElement("a");
        link.href = urlFinal;
        link.setAttribute("download", "");

        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    }

    if (btnExportarCsvHistorico) {
        btnExportarCsvHistorico.addEventListener("click", function () {
            executarDownloadHistorico("/usuarios/historico/exportar-csv/");

            if (typeof mostrarAlerta === "function") {
                mostrarAlerta("Exportação CSV iniciada!", "sucesso");
            }
        });
    }

    if (btnExportarExcelHistorico) {
        btnExportarExcelHistorico.addEventListener("click", function () {
            executarDownloadHistorico("/usuarios/historico/exportar-excel/");

            if (typeof mostrarAlerta === "function") {
                mostrarAlerta("Exportação Excel iniciada!", "sucesso");
            }
        });
    }

    if (btnExportarPdfHistorico) {
        btnExportarPdfHistorico.addEventListener("click", function () {
            executarDownloadHistorico("/usuarios/historico/exportar-pdf/");

            if (typeof mostrarAlerta === "function") {
                mostrarAlerta("Exportação PDF iniciada!", "sucesso");
            }
        });
    }

    /* =========================================
11. PAUSAR / ATIVAR GRAVAÇÃO
    ========================================= */
    function renderizarBadgeStatusPausa(estaPausado) {
        if (!badgeStatusPausaAtual) return;

        if (estaPausado) {
            badgeStatusPausaAtual.className = "modal-status-pausa-badge pausado";
            badgeStatusPausaAtual.innerHTML =
                `<i class="fa-solid fa-circle-pause"></i> Gravação pausada`;
        } else {
            badgeStatusPausaAtual.className = "modal-status-pausa-badge ativo";
            badgeStatusPausaAtual.innerHTML =
                `<i class="fa-solid fa-circle-check"></i> Gravando normalmente`;
        }
    }


    /* =========================================
    MODAL DE PAUSA DO HISTÓRICO DE USUÁRIOS
    ========================================= */
    if (btnAbrirModalPausa && modalPausa) {
        btnAbrirModalPausa.addEventListener("click", async function (e) {
            e.preventDefault();
            e.stopPropagation();

            try {
                const res = await fetch("/usuarios/historico/status-pausa/");

                if (res.ok) {
                    const dados = await res.json();
                    renderizarBadgeStatusPausa(dados.pausado);
                }
            } catch (err) {
                console.error("Erro ao consultar status da gravação:", err);
            }

            const modalElemento = modalPausa._element;

            if (!modalElemento) {
                console.error("Elemento do modal de pausa não encontrado.");
                return;
            }

            // Cria um backdrop exclusivo para a pausa dos usuários
            if (!document.querySelector(".backdrop-pausa-historico-usuarios")) {
                const backdrop = document.createElement("div");
                backdrop.className = "backdrop-pausa-historico-usuarios";
                document.body.appendChild(backdrop);
            }

            // Impede que o Bootstrap crie outro backdrop
            const modal = bootstrap.Modal.getOrCreateInstance(
                modalElemento,
                { backdrop: false }
            );

            modal.show();
        });
    }

    // Remove o backdrop quando o modal de pausa for fechado
    if (modalPausa) {
        modalPausa._element?.addEventListener(
            "hidden.bs.modal",
            function () {
                document
                    .querySelector(".backdrop-pausa-historico-usuarios")
                    ?.remove();
            }
        );
    }


    async function alternarStatusGravacaoHistorico(acao) {
        const csrfToken = getCSRFToken();

        try {
            if (btnSimAtivarHistorico) btnSimAtivarHistorico.disabled = true;
            if (btnNaoPausarHistorico) btnNaoPausarHistorico.disabled = true;

            const res = await fetch("/usuarios/historico/status-pausa/", {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken,
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ acao: acao })
            });

            const dados = await res.json();
            renderizarBadgeStatusPausa(dados.pausado);

            if (dados.ja_estava) {
                if (typeof mostrarAlerta === "function") {
                    mostrarAlerta(dados.mensagem, "alerta");
                } else {
                    alert(dados.mensagem);
                }

            } else if (dados.sucesso) {
                if (modalPausa) modalPausa.hide();

                if (typeof mostrarAlerta === "function") {
                    mostrarAlerta(dados.mensagem, "sucesso");
                } else {
                    alert(dados.mensagem);
                }

            } else {
                throw new Error(dados.mensagem || "Erro ao atualizar status.");
            }

        } catch (erro) {
            console.error("Erro ao alterar pausa:", erro);

            if (typeof mostrarAlerta === "function") {
                mostrarAlerta(
                    erro.message || "Erro de comunicação com o servidor.",
                    "erro"
                );
            }

        } finally {
            if (btnSimAtivarHistorico) btnSimAtivarHistorico.disabled = false;
            if (btnNaoPausarHistorico) btnNaoPausarHistorico.disabled = false;
        }
    }

    if (btnSimAtivarHistorico) {
        btnSimAtivarHistorico.addEventListener("click", () => {
            alternarStatusGravacaoHistorico("ativar");
        });
    }

    if (btnNaoPausarHistorico) {
        btnNaoPausarHistorico.addEventListener("click", () => {
            alternarStatusGravacaoHistorico("pausar");
        });
    }

    /* =========================================
12. ORDENAÇÃO DO HISTÓRICO
    ========================================= */
    if (btnAbrirModalOrdenar && modalOrdenar) {
        btnAbrirModalOrdenar.addEventListener("click", function (e) {
            e.preventDefault();
            e.stopPropagation();

            if (tipoOrdenacaoHistorico) {
                tipoOrdenacaoHistorico.value = ordemHistoricoAtual;
            }

            const modalElemento = modalOrdenar._element;

            if (!modalElemento) {
                console.error("Elemento do modal de ordenação não encontrado.");
                return;
            }

            // Cria um backdrop exclusivo para a ordenação dos usuários
            if (!document.querySelector(".backdrop-ordenacao-historico-usuarios")) {
                const backdrop = document.createElement("div");
                backdrop.className = "backdrop-ordenacao-historico-usuarios";
                document.body.appendChild(backdrop);
            }

            // Impede que o Bootstrap crie outro backdrop
            const modal = bootstrap.Modal.getOrCreateInstance(
                modalElemento,
                { backdrop: false }
            );

            modal.show();
        });
    }

    // Remove o backdrop quando o modal de ordenação for fechado
    if (modalOrdenar) {
        modalOrdenar._element?.addEventListener(
            "hidden.bs.modal",
            function () {
                document
                    .querySelector(".backdrop-ordenacao-historico-usuarios")
                    ?.remove();
            }
        );
    }
    if (btnExecutarOrdenacaoHistorico) {
        btnExecutarOrdenacaoHistorico.addEventListener("click", async function () {
            const direcao = tipoOrdenacaoHistorico
                ? tipoOrdenacaoHistorico.value
                : "desc";

            if (modalOrdenar) modalOrdenar.hide();

            await carregarHistoricoUsuarios(true, direcao, filtroDataAtual);

            if (typeof mostrarAlerta === "function") {
                const textoDirecao = direcao === "asc"
                    ? "crescente (antigos primeiro)"
                    : "decrescente (recentes primeiro)";

                mostrarAlerta(
                    `Histórico ordenado em ordem ${textoDirecao}!`,
                    "sucesso"
                );
            }
        });
    }

    /* =========================================
13. FILTRAGEM DO HISTÓRICO (DATA E HORA)
    ========================================= */
    if (btnAbrirModalFiltro && modalFiltro) {
        btnAbrirModalFiltro.addEventListener("click", function (e) {
            e.preventDefault();
            e.stopPropagation();

            if (inputFiltroData) {
                inputFiltroData.value = filtroDataAtual;
            }

            const radio = document.querySelector(
                `input[name="filtroOrdemHora"][value="${ordemHistoricoAtual}"]`
            );

            if (radio) {
                radio.checked = true;
            }

            const modalElemento = modalFiltro._element;

            if (!modalElemento) {
                console.error("Elemento do modal de filtragem não encontrado.");
                return;
            }

            // Cria um backdrop exclusivo para a filtragem dos usuários
            if (!document.querySelector(".backdrop-filtro-historico-usuarios")) {
                const backdrop = document.createElement("div");
                backdrop.className = "backdrop-filtro-historico-usuarios";
                document.body.appendChild(backdrop);
            }

            // Impede que o Bootstrap crie outro backdrop
            const modal = bootstrap.Modal.getOrCreateInstance(
                modalElemento,
                { backdrop: false }
            );

            modal.show();
        });
    }

    // Remove o backdrop quando o modal de filtragem for fechado
    if (modalFiltro) {
        modalFiltro._element?.addEventListener(
            "hidden.bs.modal",
            function () {
                document
                    .querySelector(".backdrop-filtro-historico-usuarios")
                    ?.remove();
            }
        );
    }

    if (btnAplicarFiltro) {
        btnAplicarFiltro.addEventListener("click", async function () {
            const dataVal = inputFiltroData
                ? inputFiltroData.value.trim()
                : "";

            const radioChecked = document.querySelector(
                'input[name="filtroOrdemHora"]:checked'
            );

            const ordemVal = radioChecked
                ? radioChecked.value
                : "desc";

            if (dataVal.length > 0 && dataVal.length < 10) {
                if (typeof mostrarAlerta === "function") {
                    mostrarAlerta(
                        "Preencha a data completa (DD/MM/AAAA) ou deixe em branco.",
                        "alerta"
                    );
                }

                return;
            }

            if (modalFiltro) modalFiltro.hide();

            await carregarHistoricoUsuarios(true, ordemVal, dataVal);

            if (typeof mostrarAlerta === "function") {
                mostrarAlerta("Filtro aplicado com sucesso!", "sucesso");
            }
        });
    }

    /* =========================================
14. CLIQUE FORA PARA DESELECIONAR
    ========================================= */
    document.addEventListener("click", function (e) {
        if (processandoSaidaUsuario) return;

        const clicouNaTabelaAtivos = e.target.closest("#tbodyUsuariosAtivos");
        const clicouNoBotaoSaida = e.target.closest("#btnGerarSaida");
        const clicouNoModalSaida = e.target.closest("#modalConfirmarSaida");

        if (!clicouNaTabelaAtivos && !clicouNoBotaoSaida && !clicouNoModalSaida) {
            desmarcarLinhaAtiva();
        }

        if (modalHistoricoEl?.classList.contains("show")) {
            const clicouNaLinhaHistorico = e.target.closest(
                "#tbodyHistoricoUsuarios tr.linha-item-historico"
            );
            const clicouNoCheckMaster = e.target.closest("#checkAllHistorico");
            const clicouNoToolbar = e.target.closest(".modal-historico-toolbar");
            const clicouNoModalConfirmacao = e.target.closest("#modalConfirmarApagarHistorico");
            const clicouNoModalPausa = e.target.closest("#modalStatusPausaHistorico");
            const clicouNoModalOrdenar = e.target.closest("#modalOrdenarHistoricoUsuarios");
            const clicouNoModalFiltro = e.target.closest("#modalFiltrarHistoricoUsuarios");

            if (
                !clicouNaLinhaHistorico &&
                !clicouNoCheckMaster &&
                !clicouNoToolbar &&
                !clicouNoModalConfirmacao &&
                !clicouNoModalPausa &&
                !clicouNoModalOrdenar &&
                !clicouNoModalFiltro
            ) {
                desmarcarTodasLinhasHistorico();
            }
        }
    });

    /* =========================================
       LIMPAR VISUALIZAÇÃO DAS TABELAS
    ========================================= */
    function limparVisualizacaoTabelas() {
        desmarcarLinhaAtiva();

        if (tbodyAtivos) {
            tbodyAtivos.innerHTML = `
                <tr class="linha-vazia">
                    <td colspan="21" class="text-center py-4" style="color: #cbd5e1 !important;">
                        <i class="fa-solid fa-user-slash fa-2x mb-2 d-block" style="color: #cbd5e1 !important;"></i>
                        <span style="color: #cbd5e1 !important;">Nenhum usuário ativo exibido no momento.</span>
                    </td>
                </tr>
            `;
        }

        if (tbodyInativos) {
            tbodyInativos.innerHTML = `
                <tr class="linha-vazia">
                    <td colspan="22" class="text-center py-4" style="color: #cbd5e1 !important;">
                        <i class="fa-solid fa-user-slash fa-2x mb-2 d-block" style="color: #cbd5e1 !important;"></i>
                        <span style="color: #cbd5e1 !important;">Nenhum usuário inativo exibido no momento.</span>
                    </td>
                </tr>
            `;
        }

        if (typeof mostrarAlerta === "function") {
            mostrarAlerta("Tabelas limpas com sucesso!", "sucesso");
        }
    }

    if (btnLimparTabelas) {
        btnLimparTabelas.addEventListener("click", limparVisualizacaoTabelas);
    }

    /* =========================================
15. PESQUISA DINÂMICA NAS TABELAS
    ========================================= */
    function normalizarTexto(texto) {
        return (texto || "")
            .toLowerCase()
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "")
            .trim();
    }

    function filtrarTabela(tbody, termoPesquisa, colunasTotal, tipoNome) {
        if (!tbody) return;

        const termo = normalizarTexto(termoPesquisa);
        const linhas = tbody.querySelectorAll(
            "tr:not(.linha-vazia):not(.linha-sem-busca)"
        );

        let encontrados = 0;

        if (
            tbody.querySelectorAll(
                ".linha-vazia, .sem-registros-verificar-usuarios"
            ).length > 0
        ) {
            return;
        }

        linhas.forEach(linha => {
            const conteudoLinha = normalizarTexto(linha.textContent);

            if (conteudoLinha.includes(termo)) {
                linha.style.display = "";
                encontrados++;
            } else {
                linha.style.display = "none";

                if (linha.classList.contains("linha-selecionada")) {
                    desmarcarLinhaAtiva();
                }
            }
        });

        const linhaExistenteAviso = tbody.querySelector(".linha-sem-busca");

        if (encontrados === 0 && termo !== "") {
            if (!linhaExistenteAviso) {
                const tr = document.createElement("tr");
                tr.className = "linha-sem-busca";

                tr.innerHTML = `
                    <td colspan="${colunasTotal}" class="text-center py-4" style="color: #cbd5e1 !important;">
                        <i class="fa-solid fa-magnifying-glass fa-2x mb-2 d-block" style="color: #cbd5e1 !important;"></i>
                        <span style="color: #cbd5e1 !important;">Nenhum usuário ${tipoNome} corresponde à sua busca "${termoPesquisa}".</span>
                    </td>
                `;

                tbody.appendChild(tr);
            }
        } else if (linhaExistenteAviso) {
            linhaExistenteAviso.remove();
        }
    }

    if (inputPesquisaAtivos) {
        inputPesquisaAtivos.addEventListener("input", () => {
            filtrarTabela(
                tbodyAtivos,
                inputPesquisaAtivos.value,
                21,
                "ativo"
            );
        });
    }

    if (btnPesquisarAtivos) {
        btnPesquisarAtivos.addEventListener("click", () => {
            filtrarTabela(
                tbodyAtivos,
                inputPesquisaAtivos?.value || "",
                21,
                "ativo"
            );
        });
    }

    if (inputPesquisaInativos) {
        inputPesquisaInativos.addEventListener("input", () => {
            filtrarTabela(
                tbodyInativos,
                inputPesquisaInativos.value,
                22,
                "inativo"
            );
        });
    }

    if (btnPesquisarInativos) {
        btnPesquisarInativos.addEventListener("click", () => {
            filtrarTabela(
                tbodyInativos,
                inputPesquisaInativos?.value || "",
                22,
                "inativo"
            );
        });
    }

    /* =========================================
16. EXPORTAÇÃO DE USUÁRIOS (EXCEL)
    ========================================= */
    if (btnAbrirModalExportarExcel && modalEscolhaExportarExcel) {
        btnAbrirModalExportarExcel.addEventListener("click", function () {
            modalEscolhaExportarExcel.show();
        });
    }

    if (btnConfirmarExportarExcelUsuarios) {
        btnConfirmarExportarExcelUsuarios.addEventListener("click", function () {
            const tipo = tipoExportacaoExcel
                ? tipoExportacaoExcel.value
                : "todos";

            if (modalEscolhaExportarExcel) {
                modalEscolhaExportarExcel.hide();
            }

            const link = document.createElement("a");
            link.href = `/usuarios/exportar-excel/?tipo=${tipo}`;
            link.setAttribute("download", "");

            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);

            if (typeof mostrarAlerta === "function") {
                mostrarAlerta(
                    "Exportação de usuários iniciada com sucesso!",
                    "sucesso"
                );
            }
        });
    }

    /* =========================================
17. EXPORTAÇÃO DE USUÁRIOS (PDF)
    ========================================= */
    if (btnAbrirModalExportarPdf && modalEscolhaExportarPdf) {
        btnAbrirModalExportarPdf.addEventListener("click", function () {
            modalEscolhaExportarPdf.show();
        });
    }

    if (btnConfirmarExportarPdfUsuarios) {
        btnConfirmarExportarPdfUsuarios.addEventListener("click", function () {
            const tipo = tipoExportacaoPdf
                ? tipoExportacaoPdf.value
                : "todos";

            if (modalEscolhaExportarPdf) {
                modalEscolhaExportarPdf.hide();
            }

            const link = document.createElement("a");
            link.href = `/usuarios/exportar-pdf/?tipo=${tipo}`;
            link.setAttribute("download", "");

            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);

            if (typeof mostrarAlerta === "function") {
                mostrarAlerta(
                    "Exportação de PDF iniciada com sucesso!",
                    "sucesso"
                );
            }
        });
    }

});