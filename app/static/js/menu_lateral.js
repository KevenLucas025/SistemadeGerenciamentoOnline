function abrirMenuUsuario() {
    const menu = document.getElementById("menuUsuarioDropdown");

    if (menu) {
        menu.classList.toggle("ativo");
    }
}


// =========================
// FECHAR MENU AO CLICAR FORA
// =========================

document.addEventListener("click", function(event) {
    const usuario = document.querySelector(".sidebar-user");
    const menu = document.getElementById("menuUsuarioDropdown");

    if (
        usuario &&
        menu &&
        !usuario.contains(event.target) &&
        !menu.contains(event.target)
    ) {
        menu.classList.remove("ativo");
    }
});


// =========================
// CAPTURAR CSRF TOKEN
// =========================

function getCSRFToken() {
    const cookies = document.cookie.split(";");

    for (const cookie of cookies) {
        const [nome, ...valores] = cookie.trim().split("=");

        if (nome === "csrftoken") {
            return decodeURIComponent(valores.join("="));
        }
    }

    return "";
}


// =========================
// CONTROLE DO PLANO PRO
// =========================

window.PlanoPRO = (function () {
    const CHAVE_STORAGE = "sigo_plano_pro_ativo";

    function isAtivo() {
        return localStorage.getItem(CHAVE_STORAGE) === "true";
    }

    function definirAtivo(ativo) {
        localStorage.setItem(CHAVE_STORAGE, ativo ? "true" : "false");
        document.dispatchEvent(
            new CustomEvent("planoProAlterado", {
                detail: { ativo: Boolean(ativo) }
            })
        );
        aplicarNaTela();
    }

    function aplicarNaTela() {
        const ativo = isAtivo();

        // Oculta ou exibe o card de upgrade PRO na sidebar conforme o estado da assinatura
        const upgradeContainer = document.querySelector(".sidebar-upgrade-container");
        const badgeSidebar = document.querySelector(".sidebar-upgrade-badge");
        const tituloSidebar = document.querySelector(".sidebar-upgrade h6");
        const botaoSidebar = document.getElementById("btnAbrirModalPro");

        if (upgradeContainer) {
            upgradeContainer.style.display = ativo ? "none" : "";
        }

        if (!ativo) {
            if (badgeSidebar) {
                badgeSidebar.textContent = "PRO";
            }
            if (tituloSidebar) {
                tituloSidebar.textContent = "Desbloqueie todo o potencial";
            }
            if (botaoSidebar) {
                botaoSidebar.innerHTML = 'Conhecer planos <i class="fa-solid fa-arrow-right"></i>';
            }
        }

        // Atualiza elementos internos do modal PRO conforme estado ativo/inativo
        const modalPro = document.getElementById("modalPlanoPro");
        const textoSeloModal = document.getElementById("textoSeloModalPro");
        const tituloModal = document.getElementById("tituloModalPro");
        const statusPlanoModal = document.getElementById("statusPlanoModalPro");
        const btnSimularModal = document.getElementById("btnSimularAssinaturaPro");
        const avisoModal = document.getElementById("avisoTestePro");

        if (modalPro) {
            modalPro.classList.toggle("modal-pro-ativo", ativo);
        }
        if (textoSeloModal) {
            textoSeloModal.textContent = ativo ? "PLANO JÁ ATIVO" : "PLANO PRO";
        }
        if (tituloModal) {
            tituloModal.textContent = ativo
                ? "Seu plano PRO está ativo"
                : "Eleve o nível do seu gerenciamento";
        }
        if (statusPlanoModal) {
            statusPlanoModal.textContent = ativo
                ? "Status: Plano já ativo (modo teste)"
                : "Status: Disponível para ativação";
        }
        if (btnSimularModal) {
            btnSimularModal.innerHTML = ativo
                ? '<i class="fa-solid fa-sliders"></i> Gerenciar assinatura'
                : '<i class="fa-solid fa-bolt"></i> Ativar plano PRO (teste)';
        }
        if (avisoModal && ativo) {
            avisoModal.textContent =
                "Plano já ativo: os recursos PRO estão liberados. A gestão completa de assinatura e cobrança será conectada na próxima etapa.";
        }

        // Atualiza campo "Usuário" (#editarUsuario) no modal de edição
        const inputUsuario = document.getElementById("editarUsuario");
        const campoWrapper = inputUsuario?.closest(".campo-editar-usuario");
        const campoInputBox = inputUsuario?.closest(".campo-pro-input");
        const badgePro = campoWrapper?.querySelector(".badge-pro");
        const iconeCadeado = campoWrapper?.querySelector(".icone-cadeado-pro");
        const avisoPro = campoWrapper?.querySelector(".campo-pro-aviso");
        const formSemPermissao = document
            .getElementById("formEditarUsuario")
            ?.classList.contains("sem-permissao-edicao");

        const podeEditarUsuario = Boolean(ativo && !formSemPermissao);

        if (campoWrapper) {
            campoWrapper.classList.toggle("campo-pro-bloqueado", !ativo);
            campoWrapper.classList.toggle("campo-pro-desbloqueado", ativo);
        }

        if (campoInputBox) {
            campoInputBox.classList.toggle("campo-pro-input-bloqueado", !podeEditarUsuario);
            campoInputBox.classList.toggle("campo-pro-input-liberado", podeEditarUsuario);
        }

        if (inputUsuario) {
            if (podeEditarUsuario) {
                inputUsuario.removeAttribute("readonly");
                inputUsuario.removeAttribute("disabled");
                inputUsuario.readOnly = false;
                inputUsuario.disabled = false;
                inputUsuario.style.cursor = "text";
            } else {
                inputUsuario.readOnly = true;
                inputUsuario.disabled = true;
                inputUsuario.style.cursor = "not-allowed";
            }
        }

        if (badgePro) {
            badgePro.style.display = ativo ? "none" : "";
        }

        if (iconeCadeado) {
            iconeCadeado.style.display = ativo ? "none" : "";
        }

        if (avisoPro) {
            avisoPro.style.display = ativo ? "none" : "";
        }
    }

    document.addEventListener("DOMContentLoaded", aplicarNaTela);

    return {
        isAtivo,
        definirAtivo,
        aplicarNaTela
    };
})();


// =========================
// CONTROLE DE STATUS DO USUÁRIO
// =========================

document.addEventListener("DOMContentLoaded", () => {

    const containerStatus = document.getElementById("containerStatusUsuario");
    const indicador = document.getElementById("statusUsuario");
    const avatarTopbar = document.getElementById("topbarUserAvatar");
    const avatarHeader = document.getElementById("dropdownHeaderAvatar");
    const indicadorHeader = document.getElementById("statusIndicadorHeader");
    const textoHeader = document.getElementById("statusTextoHeader");

    const textosStatus = {
        online: "Online",
        ausente: "Ausente",
        transferencias: "Apenas transferências",
        offline: "Offline"
    };

    const coresBorda = {
        online: "#22c55e",
        ausente: "#f59e0b",
        transferencias: "#38bdf8",
        offline: "#6b7280"
    };

    // URL para salvar o status
    const URL_STATUS = "/atualizar-status/";

    // Status atualmente confirmado pelo banco
    let statusSalvo = containerStatus?.dataset.statusInicial || "online";

    // Evita múltiplas gravações simultâneas
    let salvandoStatus = false;


    // =========================
    // APLICAR STATUS VISUALMENTE
    // =========================

    function aplicarStatus(status) {

        const cor = coresBorda[status] || "#22c55e";

        // Topbar
        if (avatarTopbar) {
            avatarTopbar.className = `sidebar-user-avatar ${status}`;
            avatarTopbar.style.borderColor = cor;
        }

        if (indicador) {
            indicador.className = `status-indicador ${status}`;
            indicador.style.backgroundColor = cor;
        }

        // Dropdown
        if (avatarHeader) {
            avatarHeader.className = `dropdown-user-avatar ${status}`;
            avatarHeader.style.borderColor = cor;
        }

        if (indicadorHeader) {
            indicadorHeader.className = `status-indicador-header ${status}`;
            indicadorHeader.style.backgroundColor = cor;
        }

        // Texto
        if (textoHeader) {
            textoHeader.textContent = textosStatus[status] || "Online";
        }

        // Opção selecionada
        document.querySelectorAll(".status-opcao").forEach(item => {

            if (item.dataset.status === status) {
                item.classList.add("ativo");
            } else {
                item.classList.remove("ativo");
            }

        });

        // Atualiza o atributo local
        if (containerStatus) {
            containerStatus.dataset.statusInicial = status;
        }
    }


    // =========================
    // INICIALIZAÇÃO
    // =========================

    aplicarStatus(statusSalvo);


    // =========================
    // SALVAR STATUS NO BANCO
    // =========================

    async function salvarStatus(status) {

        if (salvandoStatus) {
            return;
        }

        const statusAnterior = statusSalvo;

        // Não envia se já estiver selecionado
        if (status === statusSalvo) {
            return;
        }

        salvandoStatus = true;

        const formData = new FormData();
        formData.append("status", status);

        try {

            const resposta = await fetch(URL_STATUS, {
                method: "POST",
                headers: {
                    "X-CSRFToken": getCSRFToken()
                },
                body: formData
            });

            const data = await resposta.json();

            if (!resposta.ok || !data.sucesso) {
                throw new Error(
                    data.mensagem || "Não foi possível atualizar o status."
                );
            }

            // Atualiza somente após confirmação do backend
            statusSalvo = data.status;

            aplicarStatus(statusSalvo);

            console.log("Status salvo no banco:", statusSalvo);

        } catch (erro) {

            console.error("Erro ao salvar status:", erro);

            // Recupera o status anterior
            statusSalvo = statusAnterior;
            aplicarStatus(statusAnterior);

            if (typeof mostrarAlerta === "function") {
                mostrarAlerta(
                    "Não foi possível salvar seu status. Tente novamente.",
                    "erro"
                );
            }

        } finally {

            salvandoStatus = false;

        }
    }


    // =========================
    // EVENTOS DAS OPÇÕES DE STATUS
    // =========================

    document.querySelectorAll(".status-opcao").forEach(opcao => {

        opcao.addEventListener("click", function() {

            const status = this.dataset.status;

            if (!status || salvandoStatus) {
                return;
            }

            salvarStatus(status);

        });

    });

    const btnAbrir = document.getElementById("btnAbrirModalPro");
    const modal = document.getElementById("modalPlanoPro");
    const btnFechar = document.getElementById("fecharModalPro");
    const btnCancelar = document.getElementById("btnCancelarModalPro");
    const btnSimular = document.getElementById("btnSimularAssinaturaPro");
    const aviso = document.getElementById("avisoTestePro");

    window.PlanoPRO.aplicarNaTela();

    if (!btnAbrir || !modal) return;

    function abrirModalPro() {
        window.PlanoPRO.aplicarNaTela();
        modal.classList.add("ativo");
        modal.setAttribute("aria-hidden", "false");
        document.body.style.overflow = "hidden";
    }

    function fecharModalPro() {
        modal.classList.remove("ativo");
        modal.setAttribute("aria-hidden", "true");
        document.body.style.overflow = "";
    }

    btnAbrir.addEventListener("click", function (event) {
        event.preventDefault();
        abrirModalPro();
    });

    btnFechar?.addEventListener("click", fecharModalPro);
    btnCancelar?.addEventListener("click", fecharModalPro);

    modal.addEventListener("click", function (event) {
        if (event.target === modal) {
            fecharModalPro();
        }
    });

    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape" && modal.classList.contains("ativo")) {
            fecharModalPro();
        }
    });

    btnSimular?.addEventListener("click", function () {
        if (window.PlanoPRO.isAtivo()) {
            fecharModalPro();
            window.location.href = "/configuracoes/?aba=assinaturas";
            return;
        }

        btnSimular.disabled = true;
        btnSimular.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Aprovando assinatura...';

        setTimeout(function () {
            window.PlanoPRO.definirAtivo(true);

            if (aviso) {
                aviso.textContent =
                    "Plano PRO aprovado em modo de teste! O campo @usuário agora está desbloqueado na edição rápida.";
            }

            btnSimular.disabled = false;
            btnSimular.innerHTML = '<i class="fa-solid fa-sliders"></i> Gerenciar assinatura';

            setTimeout(fecharModalPro, 600);
        }, 500);
    });

});