document.addEventListener("DOMContentLoaded", async function () {
    const configEl = document.getElementById("config-verificacao-estoque");
    const modalEl = document.getElementById("modalEstoqueBaixoGlobal");
    const corpoModal = document.getElementById("corpoModalEstoqueBaixo");

    if (!configEl || !modalEl || !corpoModal) return;

    const urlVerificar = configEl.dataset.url;
    if (!urlVerificar) return;

    function calcularIntervaloMs(valor, unidade) {
        const qtd = Math.max(1, Number(valor) || 1);
        const minuto = 60 * 1000;
        const hora = 60 * minuto;
        const dia = 24 * hora;

        switch (unidade) {
            case "minutos": return qtd * minuto;
            case "horas":   return qtd * hora;
            case "dias":    return qtd * dia;
            case "meses":   return qtd * 30 * dia;
            case "anos":    return qtd * 365 * dia;
            default:        return 4 * hora;
        }
    }

    function renderizarModalEstoqueBaixo(dados) {
        if (dados.agrupado) {
            corpoModal.innerHTML = `
                <p class="mb-2">
                    Atenção! Atualmente existem <strong>${dados.total} produtos</strong> com estoque
                    menor ou igual ao limite mínimo definido (<strong>${dados.limite}</strong>).
                </p>
                <small class="small-acessar-tela">
                    Acesse a tela de estoque para visualizar todos os itens críticos e realizar a reposição.
                </small>
            `;
        } else if (dados.total === 1) {
            const p = dados.produtos[0];
            corpoModal.innerHTML = `
                <p class="mb-0">
                    O produto <strong>${p.nome}</strong> está com apenas
                    <strong>${p.quantidade}</strong> unidade(s) em estoque
                    (limite mínimo configurado: <strong>${dados.limite}</strong>).
                </p>
            `;
        } else {
            const listaHTML = dados.produtos
                .map(p => `
                    <li class="list-group-item d-flex justify-content-between align-items-center bg-transparent text-reset">
                        <span>${p.nome}</span>
                        <span class="badge bg-warning text-dark">${p.quantidade} un.</span>
                    </li>
                `)
                .join("");

            corpoModal.innerHTML = `
                <p class="mb-2">
                    Os seguintes produtos atingiram o limite mínimo de estoque (<strong>${dados.limite}</strong>):
                </p>
                <ul class="list-group list-group-flush">
                    ${listaHTML}
                </ul>
            `;
        }

        const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
        modal.show();
    }

    async function verificarEstoqueBaixo(ignorarTempo = false) {
        try {
            const resposta = await fetch(urlVerificar);
            if (!resposta.ok) return;

            const dados = await resposta.json();

            if (!dados.ativo || dados.total === 0) {
                localStorage.removeItem("alerta_estoque_controle");
                if (ignorarTempo) {
                    console.info("Nenhum produto com estoque baixo encontrado no momento (ou alerta desativado).");
                }
                return;
            }

            const agora = Date.now();
            const intervaloMs = calcularIntervaloMs(dados.intervalo_valor, dados.intervalo_unidade);
            const assinaturaAtual = `${dados.total}_${dados.limite}_${dados.intervalo_valor}_${dados.intervalo_unidade}_${dados.produtos.map(p => `${p.id}:${p.quantidade}`).join(",")}`;
            const salvo = JSON.parse(localStorage.getItem("alerta_estoque_controle") || "null");

            // Evita abrir o modal repetidamente antes do tempo configurado expirar
            if (!ignorarTempo && salvo && salvo.assinatura === assinaturaAtual && (agora - salvo.timestamp) < intervaloMs) {
                return;
            }

            localStorage.setItem("alerta_estoque_controle", JSON.stringify({
                assinatura: assinaturaAtual,
                timestamp: agora
            }));

            renderizarModalEstoqueBaixo(dados);
        } catch (erro) {
            console.error("Erro ao verificar estoque baixo:", erro);
        }
    }

    // Verificação automática ao carregar a página
    await verificarEstoqueBaixo(false);

    // =====================================================
    // TESTE VISUAL — MODAL DE ESTOQUE BAIXO GLOBAL
    // =====================================================
    window.testarModalEstoqueBaixoGlobal = async function (usarDadosExemplo = false) {
        localStorage.removeItem("alerta_estoque_controle");

        if (usarDadosExemplo) {
            renderizarModalEstoqueBaixo({
                ativo: true,
                limite: 5,
                total: 2,
                agrupado: false,
                produtos: [
                    { id: 1, nome: "Produto Teste A", quantidade: 2 },
                    { id: 2, nome: "Produto Teste B", quantidade: 4 }
                ]
            });
            console.log("Teste visual exibido com produtos de exemplo.");
            return;
        }

        await verificarEstoqueBaixo(true);
    };

    console.log("Teste do modal de estoque baixo registrado.");
});