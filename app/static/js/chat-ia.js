/* =====================================================
   ASSISTENTE IA + SUPORTE HUMANO (TELEGRAM)
===================================================== */

document.addEventListener("DOMContentLoaded", function () {

    const btnAbrirChatIA = document.getElementById("btnAbrirChatIA");
    const btnFecharChatIA = document.getElementById("btnFecharChatIA");
    const chatIA = document.getElementById("chatIA");
    const inputChatIA = document.getElementById("inputChatIA");
    const btnEnviarChatIA = document.getElementById("btnEnviarChatIA");
    const chatIAMensagens = document.getElementById("chatIAMensagens");

    const inputImagemChatIA = document.getElementById("inputImagemChatIA");
    const btnAnexarImagemIA = document.getElementById("btnAnexarImagemIA");
    const menuAnexoChatIA = document.getElementById("menuAnexoChatIA");
    const previewImagemChatIA = document.getElementById("previewImagemChatIA");

    if (!chatIA || !chatIAMensagens) {
        return;
    }

    const CHAVE_HISTORICO_IA = "chat_ia_historico_sessao";
    const CHAVE_ESTADO_ABERTO_IA = "chat_ia_aberto_sessao";

    const ALTURA_MIN_INPUT_IA = 36;
    const ALTURA_MAX_INPUT_IA = 148;

    const LIMITES_MB = {
        imagem: 30,
        video: 50,
        arquivo: 25
    };

    const ACCEPT_POR_TIPO = {
        imagem: "image/*",
        video: "video/mp4,video/webm,video/quicktime,video/x-matroska,video/*",
        arquivo: ".pdf,.doc,.docx,.xls,.xlsx,.csv,.txt,.ppt,.pptx,.zip,.rar,.7z,.json,.xml"
    };

    /* Estado do atendimento humano */
    let modoHumano = false;
    let chamadoIdAtual = null;
    let ultimoIdMensagem = 0;
    let pollingTimer = null;
    let arquivoPendente = null;
    let tipoArquivoPendente = null;
    let tentativaRetencaoFeita = false;


    /* =================================================
       AUTO-RESIZE E SCROLL DO INPUT / TEXTAREA
    ================================================= */

    function ajustarAlturaInputChatIA() {
        if (!inputChatIA) return;

        inputChatIA.style.height = "auto";
        const alturaDesejada = Math.min(
            Math.max(inputChatIA.scrollHeight, ALTURA_MIN_INPUT_IA),
            ALTURA_MAX_INPUT_IA
        );
        inputChatIA.style.height = `${alturaDesejada}px`;
        inputChatIA.style.overflowY =
            inputChatIA.scrollHeight > ALTURA_MAX_INPUT_IA ? "auto" : "hidden";

        const containerInput = inputChatIA.closest(".chat-ia-input");
        if (containerInput) {
            containerInput.classList.toggle(
                "expandido",
                inputChatIA.scrollHeight > ALTURA_MIN_INPUT_IA + 12
            );
        }
    }

    inputChatIA?.addEventListener("input", ajustarAlturaInputChatIA);

    window.resetarAlturaInputChatIA = function () {
        if (!inputChatIA) return;
        inputChatIA.value = "";
        ajustarAlturaInputChatIA();
    };


    /* =================================================
       PERSISTÊNCIA NA SESSÃO (ENTRE PÁGINAS)
    ================================================= */

    function gerarUUID() {
        if (
            typeof crypto !== "undefined" &&
            typeof crypto.randomUUID === "function"
        ) {
            return crypto.randomUUID();
        }

        return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(
            /[xy]/g,
            function (caractere) {
                const aleatorio = (Math.random() * 16) | 0;
                const valor =
                    caractere === "x"
                        ? aleatorio
                        : (aleatorio & 0x3) | 0x8;
                return valor.toString(16);
            }
        );
    }

    function obterHistoricoSalvo() {
        try {
            const bruto = sessionStorage.getItem(CHAVE_HISTORICO_IA);
            const lista = bruto ? JSON.parse(bruto) : [];
            return Array.isArray(lista) ? lista : [];
        } catch (erro) {
            console.warn("Não foi possível ler o histórico do chat:", erro);
            return [];
        }
    }

    function salvarHistorico(lista) {
        try {
            const recortada = lista.slice(-60);
            sessionStorage.setItem(
                CHAVE_HISTORICO_IA,
                JSON.stringify(recortada)
            );
        } catch (erro) {
            console.warn("Não foi possível salvar o histórico do chat:", erro);
        }
    }

    function registrarMensagemNoHistorico(item) {
        const historico = obterHistoricoSalvo();
        historico.push(item);
        salvarHistorico(historico);
    }

    function atualizarAvaliacaoNoHistorico(respostaId, avaliacao) {
        const historico = obterHistoricoSalvo();
        const registro = historico.find(
            item => item.respostaId === respostaId
        );
        if (registro) {
            registro.avaliacaoSelecionada = avaliacao;
            salvarHistorico(historico);
        }
    }


    /* =================================================
       ABRIR / FECHAR CHAT
    ================================================= */

    btnAbrirChatIA?.addEventListener("click", function () {
        btnAbrirChatIA.classList.remove("animando");
        void btnAbrirChatIA.offsetWidth;
        btnAbrirChatIA.classList.add("animando");

        chatIA.classList.add("aberto");
        sessionStorage.setItem(CHAVE_ESTADO_ABERTO_IA, "true");

        ajustarAlturaInputChatIA();
        inputChatIA?.focus();
    });

    btnFecharChatIA?.addEventListener("click", function () {
        chatIA.classList.remove("aberto");
        fecharMenuAnexo();
        sessionStorage.setItem(CHAVE_ESTADO_ABERTO_IA, "false");
    });


    /* =================================================
       MENU DE ANEXO + VALIDAÇÃO DE TAMANHO + PRINT
    ================================================= */

    function fecharMenuAnexo() {
        if (menuAnexoChatIA) {
            menuAnexoChatIA.style.display = "none";
        }
    }

    function alternarMenuAnexo() {
        if (!menuAnexoChatIA) {
            inputImagemChatIA?.click();
            return;
        }
        const estaVisivel = menuAnexoChatIA.style.display === "block";
        menuAnexoChatIA.style.display = estaVisivel ? "none" : "block";
    }

    btnAnexarImagemIA?.addEventListener("click", function (event) {
        event.stopPropagation();
        alternarMenuAnexo();
    });

    menuAnexoChatIA?.querySelectorAll("[data-tipo-anexo]").forEach(function (botao) {
        botao.addEventListener("click", function (event) {
            event.stopPropagation();
            const tipoSelecionado = botao.getAttribute("data-tipo-anexo") || "arquivo";
            tipoArquivoPendente = tipoSelecionado;
            fecharMenuAnexo();
            if (inputImagemChatIA) {
                inputImagemChatIA.setAttribute("accept", ACCEPT_POR_TIPO[tipoSelecionado] || "*");
                inputImagemChatIA.click();
            }
        });
    });

    document.addEventListener("click", function (event) {
        if (
            menuAnexoChatIA &&
            menuAnexoChatIA.style.display === "block" &&
            !menuAnexoChatIA.contains(event.target) &&
            event.target !== btnAnexarImagemIA &&
            !btnAnexarImagemIA?.contains(event.target)
        ) {
            fecharMenuAnexo();
        }
    });

    function detectarCategoriaArquivo(arquivo) {
        const nome = (arquivo?.name || "").toLowerCase();
        const mime = (arquivo?.type || "").toLowerCase();

        if (
            mime.startsWith("image/") ||
            /\.(png|jpe?g|gif|webp)$/i.test(nome)
        ) {
            return "imagem";
        }
        if (
            mime.startsWith("video/") ||
            /\.(mp4|mov|webm|mkv|avi)$/i.test(nome)
        ) {
            return "video";
        }
        return "arquivo";
    }

    function definirArquivoPendente(arquivo, categoriaForcada = null) {
        if (!arquivo) return;

        const categoria = categoriaForcada || detectarCategoriaArquivo(arquivo);
        const limiteMb = LIMITES_MB[categoria] || 25;
        const limiteBytes = limiteMb * 1024 * 1024;

        if (arquivo.size > limiteBytes) {
            adicionarMensagem(
                `O arquivo "${arquivo.name || "anexo"}" excede o limite de ${limiteMb} MB para ${categoria}.`,
                "sistema"
            );
            limparArquivoPendente();
            return;
        }

        arquivoPendente = arquivo;
        tipoArquivoPendente = categoria;

        if (previewImagemChatIA) {
            const urlTemp = URL.createObjectURL(arquivo);
            let miniaturaHtml = `<i class="fa-solid fa-file-lines" style="font-size:18px;color:#22c55e;"></i>`;
            if (categoria === "imagem") {
                miniaturaHtml = `<img src="${urlTemp}" alt="Prévia" style="width:36px;height:36px;object-fit:cover;border-radius:4px;" />`;
            } else if (categoria === "video") {
                miniaturaHtml = `<i class="fa-solid fa-video" style="font-size:18px;color:#7b61ff;"></i>`;
            }

            previewImagemChatIA.style.display = "flex";
            previewImagemChatIA.style.alignItems = "center";
            previewImagemChatIA.style.justifyContent = "space-between";
            previewImagemChatIA.style.gap = "8px";
            previewImagemChatIA.innerHTML = `
                <span style="display:flex;align-items:center;gap:8px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">
                    ${miniaturaHtml}
                    <span>${arquivo.name || (categoria === "imagem" ? "print.png" : "anexo")}</span>
                </span>
                <button type="button" id="btnRemoverImagemIA" style="background:none;border:none;color:#ef4444;cursor:pointer;font-weight:700;">✕</button>
            `;
            document
                .getElementById("btnRemoverImagemIA")
                ?.addEventListener("click", limparArquivoPendente);
        }
    }

    function limparArquivoPendente() {
        arquivoPendente = null;
        tipoArquivoPendente = null;
        if (inputImagemChatIA) {
            inputImagemChatIA.value = "";
            inputImagemChatIA.removeAttribute("accept");
        }
        if (previewImagemChatIA) {
            previewImagemChatIA.innerHTML = "";
            previewImagemChatIA.style.display = "none";
        }
    }

    inputImagemChatIA?.addEventListener("change", function (event) {
        const arquivo = event.target.files?.[0];
        if (arquivo) {
            definirArquivoPendente(arquivo, tipoArquivoPendente);
        }
    });

    inputChatIA?.addEventListener("paste", function (event) {
        const itens = event.clipboardData?.items || [];
        for (let i = 0; i < itens.length; i++) {
            const item = itens[i];
            if (item.kind === "file" && item.type.startsWith("image/")) {
                event.preventDefault();
                definirArquivoPendente(item.getAsFile(), "imagem");
                break;
            }
        }
        requestAnimationFrame(ajustarAlturaInputChatIA);
    });


    /* =================================================
       BARRA SUPERIOR DE ATENDIMENTO HUMANO
    ================================================= */

    function atualizarBarraSuporte() {
        let barra = document.getElementById("sigoBarraSuporteHumano");

        if (!modoHumano) {
            if (barra) barra.remove();
            if (inputChatIA) {
                inputChatIA.placeholder = "Digite sua dúvida...";
            }
            return;
        }

        if (inputChatIA) {
            inputChatIA.placeholder = "Escreva para o suporte humano...";
        }

        if (!barra) {
            barra = document.createElement("div");
            barra.id = "sigoBarraSuporteHumano";
            barra.style.cssText =
                "display:flex;justify-content:space-between;align-items:center;padding:8px 12px;background:#0f172a;color:#f8fafc;font-size:12px;border-bottom:1px solid #334155;gap:8px;";
            barra.innerHTML = `
                <span id="sigoLabelChamado" style="display:flex;align-items:center;gap:6px;">
                    <span style="width:8px;height:8px;border-radius:50%;background:#22c55e;display:inline-block;"></span>
                    Suporte Humano • Chamado #${chamadoIdAtual || ""}
                </span>
                <button type="button" id="btnEncerrarChamado" style="background:#dc2626;color:#fff;border:none;border-radius:4px;padding:4px 10px;cursor:pointer;font-size:11px;font-weight:600;">
                    Encerrar
                </button>
            `;
            chatIAMensagens.parentNode.insertBefore(barra, chatIAMensagens);

            document
                .getElementById("btnEncerrarChamado")
                .addEventListener("click", encerrarChamado);
        } else {
            const label = document.getElementById("sigoLabelChamado");
            if (label && chamadoIdAtual) {
                label.innerHTML = `
                    <span style="width:8px;height:8px;border-radius:50%;background:#22c55e;display:inline-block;"></span>
                    Suporte Humano • Chamado #${chamadoIdAtual}
                `;
            }
        }
    }


    /* =================================================
       ADICIONAR MENSAGEM (IA, USUÁRIO, ATENDENTE, SISTEMA)
    ================================================= */

    function extrairMidiaDaMensagem(textoStr) {
        const matchImg = textoStr.match(
            /((?:\/media\/|https?:\/\/[^\s]*\/media\/)[^\s]+\.(?:png|jpe?g|gif|webp))/i
        );
        if (matchImg) {
            return { tipoMidia: "imagem", url: matchImg[1] };
        }

        const matchVideo = textoStr.match(
            /((?:\/media\/|https?:\/\/[^\s]*\/media\/)[^\s]+\.(?:mp4|mov|webm|mkv|avi))/i
        );
        if (matchVideo) {
            return { tipoMidia: "video", url: matchVideo[1] };
        }

        const matchDoc = textoStr.match(
            /((?:\/media\/|https?:\/\/[^\s]*\/media\/)[^\s]+\.(?:pdf|docx?|xlsx?|csv|txt|pptx?|zip|rar|7z|json|xml|bin))/i
        );
        if (matchDoc) {
            return { tipoMidia: "arquivo", url: matchDoc[1] };
        }

        return null;
    }

    function criarElementoMidia(midiaInfo, altTexto, margemTopo = "6px") {
        if (!midiaInfo || !midiaInfo.url) return null;

        if (midiaInfo.tipoMidia === "imagem") {
            const img = document.createElement("img");
            img.src = midiaInfo.url;
            img.alt = altTexto;
            img.style.cssText = `max-width:100%;max-height:240px;border-radius:8px;display:block;object-fit:contain;cursor:pointer;margin-top:${margemTopo};`;
            img.addEventListener("click", function () {
                window.open(midiaInfo.url, "_blank");
            });
            return img;
        }

        if (midiaInfo.tipoMidia === "video") {
            const video = document.createElement("video");
            video.src = midiaInfo.url;
            video.controls = true;
            video.playsInline = true;
            video.preload = "metadata";
            video.style.cssText = `max-width:100%;max-height:240px;border-radius:8px;display:block;background:#0f172a;margin-top:${margemTopo};`;
            return video;
        }

        const link = document.createElement("a");
        link.href = midiaInfo.url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        const nomeExibido = decodeURIComponent(midiaInfo.url.split("/").pop() || "Arquivo");
        link.textContent = `📎 Baixar arquivo (${nomeExibido})`;
        link.style.cssText = `display:inline-flex;align-items:center;gap:6px;padding:6px 10px;border-radius:6px;background:rgba(15,23,42,0.55);color:#f8fafc;text-decoration:underline;font-size:12px;margin-top:${margemTopo};`;
        return link;
    }

    function adicionarMensagem(
        texto,
        tipo,
        perguntaRelacionada = "",
        opcoes = {}
    ) {
        const {
            salvar = true,
            respostaId = tipo === "ia" ? gerarUUID() : null,
            avaliacaoSelecionada = null,
            hora = ""
        } = opcoes;

        const mensagem = document.createElement("div");

        mensagem.classList.add(
            tipo === "usuario"
                ? "mensagem-usuario"
                : "mensagem-ia"
        );

        /* Renderização do conteúdo conforme o remetente */
        if (tipo === "atendente" || tipo === "usuario") {
            const textoStr = typeof texto === "string" ? texto : "";
            const midiaInfo = extrairMidiaDaMensagem(textoStr);

            if (tipo === "atendente") {
                const cabecalho = document.createElement("div");
                cabecalho.style.cssText =
                    "font-size:11px;font-weight:700;color:#22c55e;margin-bottom:4px;";
                cabecalho.textContent = `Suporte Técnico ${hora ? `• ${hora}` : ""}`;
                mensagem.appendChild(cabecalho);
            }

            const corpo = document.createElement("div");

            if (midiaInfo) {
                const legenda = textoStr.replace(midiaInfo.url, "").trim();

                if (legenda) {
                    const pLegenda = document.createElement("div");
                    pLegenda.textContent = legenda;
                    pLegenda.style.marginBottom = "6px";
                    corpo.appendChild(pLegenda);
                }

                const altDesc =
                    tipo === "usuario"
                        ? "Mídia enviada por você"
                        : "Mídia enviada pelo suporte";
                const elMidia = criarElementoMidia(midiaInfo, altDesc, "0px");
                if (elMidia) corpo.appendChild(elMidia);
            } else {
                corpo.textContent = textoStr;
            }

            mensagem.appendChild(corpo);
        } else if (tipo === "sistema") {
            mensagem.style.fontStyle = "italic";
            mensagem.style.opacity = "0.9";
            mensagem.textContent = texto;
        } else if (tipo === "ia") {
            if (
                typeof marked !== "undefined" &&
                typeof marked.parse === "function"
            ) {
                mensagem.innerHTML = marked.parse(texto);
            } else {
                mensagem.textContent = texto;
            }
        } else {
            mensagem.textContent = texto;
        }

        chatIAMensagens.appendChild(mensagem);

        if (salvar) {
            registrarMensagemNoHistorico({
                texto: texto,
                tipo: tipo,
                perguntaRelacionada: perguntaRelacionada,
                respostaId: respostaId,
                avaliacaoSelecionada: avaliacaoSelecionada,
                hora: hora
            });
        }

        /* Avaliação 👍👎 apenas para respostas da IA */
        if (tipo === "ia") {
            const areaAvaliacao = document.createElement("div");
            areaAvaliacao.classList.add("avaliacao-chat-ia");
            areaAvaliacao.dataset.respostaId = respostaId;

            const textoAvaliacao = document.createElement("span");
            textoAvaliacao.classList.add("avaliacao-chat-ia-texto");
            textoAvaliacao.textContent = "Esta resposta foi útil?";

            const btnPositivo = document.createElement("button");
            btnPositivo.type = "button";
            btnPositivo.classList.add("btn-avaliar-ia");
            btnPositivo.dataset.avaliacao = "positiva";
            btnPositivo.setAttribute("aria-label", "Avaliar resposta positivamente");
            btnPositivo.title = "Resposta útil";
            btnPositivo.textContent = "👍";

            const btnNegativo = document.createElement("button");
            btnNegativo.type = "button";
            btnNegativo.classList.add("btn-avaliar-ia");
            btnNegativo.dataset.avaliacao = "negativa";
            btnNegativo.setAttribute("aria-label", "Avaliar resposta negativamente");
            btnNegativo.title = "Resposta não útil";
            btnNegativo.textContent = "👎";

            const statusAvaliacao = document.createElement("span");
            statusAvaliacao.classList.add("avaliacao-chat-ia-status");
            statusAvaliacao.setAttribute("aria-live", "polite");

            const botoes = [btnPositivo, btnNegativo];

            if (avaliacaoSelecionada) {
                botoes.forEach(function (botao) {
                    const selecionado =
                        botao.dataset.avaliacao === avaliacaoSelecionada;
                    botao.classList.toggle("selecionado", selecionado);
                    botao.setAttribute(
                        "aria-pressed",
                        selecionado ? "true" : "false"
                    );
                });
                areaAvaliacao.dataset.avaliacaoSelecionada = avaliacaoSelecionada;
                statusAvaliacao.textContent = "Obrigado pela avaliação!";
            }

            areaAvaliacao.appendChild(textoAvaliacao);
            areaAvaliacao.appendChild(btnPositivo);
            areaAvaliacao.appendChild(btnNegativo);
            areaAvaliacao.appendChild(statusAvaliacao);

            mensagem.appendChild(areaAvaliacao);

            async function enviarAvaliacao(avaliacao) {
                if (areaAvaliacao.dataset.enviando === "true") {
                    return;
                }

                areaAvaliacao.dataset.enviando = "true";
                botoes.forEach(function (botao) {
                    botao.disabled = true;
                });
                statusAvaliacao.textContent = "Salvando avaliação...";

                try {
                    const idAtual = areaAvaliacao.dataset.respostaId;

                    const resposta = await fetch("/api/chat-ia/avaliar/", {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json",
                            "X-CSRFToken": obterCSRFToken()
                        },
                        body: JSON.stringify({
                            resposta_id: idAtual,
                            avaliacao: avaliacao,
                            pergunta: perguntaRelacionada,
                            resposta: texto
                        })
                    });

                    const dados = await resposta.json();

                    if (!resposta.ok || !dados.sucesso) {
                        throw new Error(
                            dados.mensagem ||
                            "Não foi possível registrar a avaliação."
                        );
                    }

                    botoes.forEach(function (botao) {
                        const selecionado =
                            botao.dataset.avaliacao === dados.avaliacao;
                        botao.classList.toggle("selecionado", selecionado);
                        botao.setAttribute(
                            "aria-pressed",
                            selecionado ? "true" : "false"
                        );
                        botao.disabled = false;
                    });

                    areaAvaliacao.dataset.avaliacaoSelecionada = dados.avaliacao;
                    statusAvaliacao.textContent = "Obrigado pela avaliação!";
                    atualizarAvaliacaoNoHistorico(idAtual, dados.avaliacao);
                } catch (erro) {
                    console.error("Erro ao registrar avaliação:", erro);
                    statusAvaliacao.textContent =
                        erro.message ||
                        "Não foi possível salvar. Tente novamente.";
                    botoes.forEach(function (botao) {
                        botao.disabled = false;
                    });
                } finally {
                    areaAvaliacao.dataset.enviando = "false";
                }
            }

            btnPositivo.addEventListener("click", function () {
                enviarAvaliacao("positiva");
            });

            btnNegativo.addEventListener("click", function () {
                enviarAvaliacao("negativa");
            });
        }

        chatIAMensagens.scrollTop = chatIAMensagens.scrollHeight;
    }


    /* =================================================
       RESTAURAR CONVERSA AO CARREGAR A PÁGINA
    ================================================= */

    function restaurarConversaSalva() {
        const historico = obterHistoricoSalvo();

        if (historico.length > 0) {
            historico.forEach(function (item) {
                adicionarMensagem(
                    item.texto,
                    item.tipo,
                    item.perguntaRelacionada || "",
                    {
                        salvar: false,
                        respostaId: item.respostaId,
                        avaliacaoSelecionada: item.avaliacaoSelecionada,
                        hora: item.hora || ""
                    }
                );
            });
        }

        if (sessionStorage.getItem(CHAVE_ESTADO_ABERTO_IA) === "true") {
            chatIA.classList.add("aberto");
            chatIAMensagens.scrollTop = chatIAMensagens.scrollHeight;
        }

        ajustarAlturaInputChatIA();
    }

    restaurarConversaSalva();


    /* =================================================
       INDICADOR DE CARREGAMENTO
    ================================================= */

    function adicionarCarregando(texto = "Estou analisando sua pergunta...") {
        const mensagem = document.createElement("div");
        mensagem.classList.add("mensagem-ia", "mensagem-carregando");
        mensagem.id = "mensagemIACarregando";
        mensagem.textContent = texto;

        chatIAMensagens.appendChild(mensagem);
        chatIAMensagens.scrollTop = chatIAMensagens.scrollHeight;
    }

    function removerCarregando() {
        const mensagem = document.getElementById("mensagemIACarregando");
        if (mensagem) {
            mensagem.remove();
        }
    }


    /* =================================================
       OBTER TOKEN CSRF
    ================================================= */

    function obterCSRFToken() {
        const cookies = document.cookie.split(";");
        for (let cookie of cookies) {
            cookie = cookie.trim();
            if (cookie.startsWith("csrftoken=")) {
                return decodeURIComponent(
                    cookie.substring("csrftoken=".length)
                );
            }
        }
        return "";
    }


    /* =================================================
       SUPORTE HUMANO (ENVIO, POLLING, ENCERRAR)
    ================================================= */

    function iniciarPollingSuporte() {
        if (pollingTimer) clearInterval(pollingTimer);
        pollingTimer = setInterval(function () {
            buscarMensagensSuporte(true);
        }, 3000);
    }

    function finalizarModoHumanoLocal(aviso = "") {
        modoHumano = false;
        chamadoIdAtual = null;
        tentativaRetencaoFeita = false;
        if (pollingTimer) {
            clearInterval(pollingTimer);
            pollingTimer = null;
        }
        atualizarBarraSuporte();
        if (aviso) {
            adicionarMensagem(aviso, "sistema");
        }
    }

    async function buscarMensagensSuporte(silencioso = false) {
        try {
            const resp = await fetch(
                `/api/suporte/mensagens/?ultimo_id=${ultimoIdMensagem}`
            );
            if (!resp.ok) return;

            const data = await resp.json();
            if (!data.sucesso) return;

            if (data.ativo) {
                if (!modoHumano) {
                    modoHumano = true;
                    chamadoIdAtual = data.chamado_id;
                    atualizarBarraSuporte();
                    iniciarPollingSuporte();
                }

                if (Array.isArray(data.mensagens)) {
                    data.mensagens.forEach(function (m) {
                        if (m.id > ultimoIdMensagem) {
                            ultimoIdMensagem = m.id;
                            if (!silencioso || m.remetente !== "usuario") {
                                adicionarMensagem(m.conteudo, m.remetente, "", {
                                    hora: m.hora || ""
                                });
                            }
                        }
                    });
                }
            } else if (modoHumano) {
                finalizarModoHumanoLocal(
                    "O atendente encerrou este atendimento. Você voltou para o Assistente IA."
                );
            }
        } catch (erro) {
            console.error("Erro no polling do suporte:", erro);
        }
    }

    function anexarMidiaAoUltimoBalaoUsuario(midiaUrl) {
        if (!midiaUrl) return;

        const midiaInfo = extrairMidiaDaMensagem(midiaUrl) || {
            tipoMidia: "arquivo",
            url: midiaUrl
        };

        const ultimoBalaoUsuario = chatIAMensagens.querySelector(
            ".mensagem-usuario:last-of-type"
        );
        if (ultimoBalaoUsuario) {
            const jaExiste = Array.from(
                ultimoBalaoUsuario.querySelectorAll("img, video, a")
            ).some(el => (el.getAttribute("src") || el.getAttribute("href")) === midiaInfo.url);

            if (!jaExiste) {
                const elMidia = criarElementoMidia(
                    midiaInfo,
                    "Mídia enviada por você",
                    "6px"
                );
                if (elMidia) ultimoBalaoUsuario.appendChild(elMidia);
            }
        }

        const historicoAtual = obterHistoricoSalvo();
        for (let i = historicoAtual.length - 1; i >= 0; i--) {
            if (historicoAtual[i].tipo === "usuario") {
                const atualTexto = historicoAtual[i].texto || "";
                if (!atualTexto.includes(midiaInfo.url)) {
                    historicoAtual[i].texto = [atualTexto, midiaInfo.url]
                        .filter(Boolean)
                        .join("\n");
                    salvarHistorico(historicoAtual);
                }
                break;
            }
        }
        chatIAMensagens.scrollTop = chatIAMensagens.scrollHeight;
    }

    async function enviarParaSuporte(
        texto,
        arquivoAnexo = null,
        apenasSalvarSemChamado = false
    ) {
        try {
            const paginaAtual = {
                rota: window.location.pathname,
                titulo: document.title
            };

            const historicoParaSuporte =
                !modoHumano && !apenasSalvarSemChamado
                    ? obterHistoricoSalvo()
                          .slice(0, -1)
                          .slice(-12)
                          .filter(item => item.tipo === "usuario" || item.tipo === "ia")
                          .map(item => ({
                              tipo: item.tipo,
                              texto: (item.texto || "").trim()
                          }))
                          .filter(item => item.texto)
                    : [];

            let resp;
            if (arquivoAnexo) {
                const formData = new FormData();
                formData.append("mensagem", texto || "");
                formData.append("imagem", arquivoAnexo, arquivoAnexo.name || "anexo");
                formData.append("pagina_atual", JSON.stringify(paginaAtual));
                if (historicoParaSuporte.length > 0) {
                    formData.append(
                        "historico_chat",
                        JSON.stringify(historicoParaSuporte)
                    );
                }
                if (apenasSalvarSemChamado) {
                    formData.append("apenas_midia", "1");
                }

                resp = await fetch("/api/suporte/enviar/", {
                    method: "POST",
                    headers: {
                        "X-CSRFToken": obterCSRFToken()
                    },
                    body: formData
                });
            } else {
                resp = await fetch("/api/suporte/enviar/", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": obterCSRFToken()
                    },
                    body: JSON.stringify({
                        mensagem: texto,
                        pagina_atual: paginaAtual,
                        historico_chat: historicoParaSuporte
                    })
                });
            }

            const data = await resp.json();
            removerCarregando();

            if (!resp.ok || !data.sucesso) {
                adicionarMensagem(
                    data.mensagem ||
                    "Não foi possível enviar a mensagem ao suporte.",
                    "sistema"
                );
                return;
            }

            const urlFinal = data.arquivo_url || data.imagem_url;
            if (urlFinal) {
                anexarMidiaAoUltimoBalaoUsuario(urlFinal);
            }

            if (apenasSalvarSemChamado) {
                return;
            }

            chamadoIdAtual = data.chamado_id;
            if (data.mensagem_id && data.mensagem_id > ultimoIdMensagem) {
                ultimoIdMensagem = data.mensagem_id;
            }

            if (!modoHumano) {
                modoHumano = true;
                atualizarBarraSuporte();
                adicionarMensagem(
                    `Chamado #${chamadoIdAtual} iniciado! Sua mensagem foi enviada para o suporte humano. Aguarde a resposta por aqui.`,
                    "sistema"
                );
                iniciarPollingSuporte();
            }
        } catch (erro) {
            console.error("Erro ao enviar para suporte:", erro);
            removerCarregando();
            adicionarMensagem(
                "Erro de conexão ao chamar o suporte humano.",
                "sistema"
            );
        }
    }

    async function encerrarChamado() {
        try {
            await fetch("/api/suporte/encerrar/", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": obterCSRFToken()
                }
            });
        } catch (erro) {
            console.error("Erro ao encerrar chamado:", erro);
        } finally {
            finalizarModoHumanoLocal(
                "Atendimento humano encerrado. Você voltou para o Assistente IA."
            );
        }
    }

    function usuarioQuerEscalarMesmoAssim(texto) {
        return /\b(n[aã]o (ajudou|resolveu|deu certo)|ainda preciso|quero humano|transfere|chama o humano|falar com humano mesmo)\b/i.test(
            texto
        );
    }


    /* =================================================
       ENVIAR MENSAGEM
    ================================================= */

    function liberarInputAposEnvio() {
        btnEnviarChatIA.disabled = false;
        inputChatIA.disabled = false;
        ajustarAlturaInputChatIA();
        inputChatIA.focus();
    }

    async function enviarMensagem() {
        const pergunta = inputChatIA.value.trim();
        const arquivoAtual = arquivoPendente;
        const tipoAtual =
            tipoArquivoPendente ||
            (arquivoAtual ? detectarCategoriaArquivo(arquivoAtual) : null);

        if (!pergunta && !arquivoAtual) {
            return;
        }

        if (!arquivoAtual && pergunta.toLowerCase() === "limpar conversa") {
            inputChatIA.value = "";
            ajustarAlturaInputChatIA();
            tentativaRetencaoFeita = false;
            limparConversa();
            return;
        }

        const textoExibicaoUsuario = pergunta || "";
        adicionarMensagem(textoExibicaoUsuario, "usuario");
        inputChatIA.value = "";
        ajustarAlturaInputChatIA();
        limparArquivoPendente();

        btnEnviarChatIA.disabled = true;
        inputChatIA.disabled = true;

        const pediuHumano =
            /\b(atendente|humano|suporte humano|falar com algu[eé]m|falar com keven|falar com suporte)\b/i.test(
                pergunta
            );

        if (modoHumano) {
            adicionarCarregando("Enviando mensagem para o suporte humano...");
            try {
                await enviarParaSuporte(pergunta, arquivoAtual, false);
            } finally {
                liberarInputAposEnvio();
            }
            return;
        }

        if (pediuHumano) {
            if (!tentativaRetencaoFeita && !usuarioQuerEscalarMesmoAssim(pergunta)) {
                tentativaRetencaoFeita = true;
                adicionarCarregando("Deixa eu tentar te ajudar primeiro...");

                try {
                    const historicoRecente = obterHistoricoSalvo()
                        .slice(0, -1)
                        .slice(-10)
                        .map(item => ({
                            role: item.tipo === "usuario" ? "user" : "assistant",
                            content: item.texto
                        }));

                    const instrucaoRetencao =
                        `O usuário pediu suporte humano ("${pergunta}"). ` +
                        `Tente ajudar primeiro de forma cordial e objetiva, pergunte qual é o problema ou dúvida específica no SIGO e informe que, caso não consiga resolver por aqui, pode transferir para o suporte humano em seguida.`;

                    const resposta = await fetch("/api/chat-ia/", {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json",
                            "X-CSRFToken": obterCSRFToken()
                        },
                        body: JSON.stringify({
                            mensagem: instrucaoRetencao,
                            historico: historicoRecente,
                            pagina_atual: {
                                rota: window.location.pathname,
                                titulo: document.title
                            }
                        })
                    });

                    const dados = await resposta.json();
                    removerCarregando();

                    if (resposta.ok && dados.sucesso && dados.resposta) {
                        adicionarMensagem(dados.resposta, "ia", pergunta);
                    } else {
                        adicionarMensagem(
                            "Posso te ajudar antes de chamar o suporte humano! Qual é a sua dúvida ou o erro que está aparecendo no SIGO? Se eu não conseguir resolver, te transfiro em seguida.",
                            "ia",
                            pergunta
                        );
                    }
                } catch (erro) {
                    console.error("Erro na retenção da IA:", erro);
                    removerCarregando();
                    adicionarMensagem(
                        "Posso te ajudar antes de chamar o suporte humano! Qual é a sua dúvida no SIGO? Se não der certo por aqui, posso transferir para o suporte.",
                        "ia",
                        pergunta
                    );
                } finally {
                    liberarInputAposEnvio();
                }
                return;
            }

            adicionarCarregando("Conectando ao suporte humano...");
            try {
                await enviarParaSuporte(pergunta, arquivoAtual, false);
            } finally {
                liberarInputAposEnvio();
            }
            return;
        }

        if (arquivoAtual && !pergunta) {
            adicionarCarregando("Salvando anexo...");
            try {
                await enviarParaSuporte("", arquivoAtual, true);
                const rotuloTipo =
                    tipoAtual === "video"
                        ? "seu vídeo"
                        : tipoAtual === "arquivo"
                            ? "seu arquivo"
                            : "sua imagem";
                adicionarMensagem(
                    `Certo, recebi ${rotuloTipo}! Qual seria a sua dúvida?`,
                    "ia",
                    "Anexo enviado"
                );
            } finally {
                liberarInputAposEnvio();
            }
            return;
        }

        adicionarCarregando();

        try {
            const historicoRecente = obterHistoricoSalvo()
                .slice(0, -1)
                .slice(-10)
                .map(item => ({
                    role: item.tipo === "usuario" ? "user" : "assistant",
                    content: item.texto
                }));

            const resposta = await fetch("/api/chat-ia/", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": obterCSRFToken()
                },
                body: JSON.stringify({
                    mensagem: pergunta,
                    historico: historicoRecente,
                    pagina_atual: {
                        rota: window.location.pathname,
                        titulo: document.title
                    }
                })
            });

            const dados = await resposta.json();
            removerCarregando();

            if (!resposta.ok || !dados.sucesso) {
                adicionarMensagem(
                    dados.mensagem ||
                    "Não foi possível obter uma resposta da IA.",
                    "ia",
                    pergunta
                );
                return;
            }

            if (dados.transferir_humano) {
                if (dados.resposta) {
                    adicionarMensagem(dados.resposta, "ia", pergunta);
                }
                adicionarCarregando("Conectando ao suporte humano...");
                await enviarParaSuporte(pergunta, arquivoAtual || null, false);
                return;
            }

            adicionarMensagem(dados.resposta, "ia", pergunta);
        } catch (erro) {
            console.error("Erro ao conversar com a IA:", erro);
            removerCarregando();
            adicionarMensagem(
                "Não foi possível conectar ao Assistente IA.",
                "ia",
                pergunta
            );
        } finally {
            liberarInputAposEnvio();
        }
    }


    /* =================================================
       BOTÃO ENVIAR E ENTER
    ================================================= */

    btnEnviarChatIA?.addEventListener("click", enviarMensagem);

    inputChatIA?.addEventListener("keydown", function (event) {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            enviarMensagem();
        }
    });


    /* =================================================
       LIMPAR CONVERSA
    ================================================= */

    function limparConversa() {
        tentativaRetencaoFeita = false;
        sessionStorage.removeItem(CHAVE_HISTORICO_IA);
        if (inputChatIA) {
            inputChatIA.value = "";
            ajustarAlturaInputChatIA();
        }

        chatIAMensagens.innerHTML = `
            <div class="mensagem-ia">
                Olá! Como posso ajudar?
            </div>
        `;
    }

    document.getElementById("btnLimparChatIA")?.addEventListener("click", function () {
        limparConversa();
    });


    /* Verifica se já existe um chamado humano aberto ao carregar/trocar de página */
    buscarMensagensSuporte(false);

});