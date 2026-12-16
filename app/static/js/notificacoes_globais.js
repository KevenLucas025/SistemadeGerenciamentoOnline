document.addEventListener("DOMContentLoaded", function () {
    const configNotif = document.getElementById("config-notificacoes-globais");
    if (!configNotif) return;

    const urlBuscar = configNotif.dataset.urlBuscar;
    const urlLerBase = configNotif.dataset.urlLer;

    function getCookie(name) {
        const match = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
        return match ? decodeURIComponent(match[2]) : "";
    }
    const csrfToken = document.querySelector("[name=csrfmiddlewaretoken]")?.value || getCookie("csrftoken");

    const exibidasNaSessao = new Set(
        JSON.parse(sessionStorage.getItem("notificacoes_exibidas_ids") || "[]")
    );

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

    function iconePorTipo(tipo) {
        switch (tipo) {
            case "cadastro": return "fa-user-plus text-info";
            case "saida": return "fa-arrow-up-from-bracket text-warning";
            case "estoque_baixo": return "fa-triangle-exclamation text-danger";
            case "alteracao": return "fa-sliders text-primary";
            default: return "fa-bell text-info";
        }
    }

    function criarToastNotificacao(notif) {
        let container = document.getElementById("containerToastsNotificacoes");
        if (!container) {
            container = document.createElement("div");
            container.id = "containerToastsNotificacoes";
            container.className = "toast-notificacoes-container";
            document.body.appendChild(container);
        }

        const horaCurta = (notif.criado_em || "").split(" ")[1] || "";

        const toast = document.createElement("div");
        toast.className = "toast-notificacao-item";
        toast.innerHTML = `
            <div class="toast-notificacao-icone">
                <i class="fa-solid ${iconePorTipo(notif.tipo)}"></i>
            </div>
            <div class="toast-notificacao-conteudo">
                <div class="toast-notificacao-topo">
                    <strong>${notif.titulo}</strong>
                    <span>${horaCurta}</span>
                </div>
                <p>${notif.mensagem}</p>
            </div>
            <button type="button" class="toast-notificacao-fechar" aria-label="Fechar">
                <i class="fa-solid fa-xmark"></i>
            </button>
        `;

        const fechar = () => {
            toast.classList.add("saindo");
            setTimeout(() => toast.remove(), 250);
            fetch(`${urlLerBase}${notif.id}/`, {
                method: "POST",
                headers: { "X-CSRFToken": csrfToken }
            }).catch(() => {});
        };

        toast.querySelector(".toast-notificacao-fechar").addEventListener("click", (e) => {
            e.stopPropagation();
            fechar();
        });

        if (notif.url_destino) {
            toast.style.cursor = "pointer";
            toast.addEventListener("click", () => {
                fechar();
                window.location.href = notif.url_destino;
            });
        }

        container.appendChild(toast);
        setTimeout(fechar, 7000);
    }

    async function checarNotificacoes() {
        try {
            const resp = await fetch(urlBuscar);
            const contentType = resp.headers.get("content-type") || "";
            if (!resp.ok || !contentType.includes("application/json")) return;

            const data = await resp.json();
            const naoLidas = (data.notificacoes || []).filter(n => !n.lida);
            let tocouSom = false;

            for (const notif of naoLidas) {
                if (exibidasNaSessao.has(notif.id)) continue;

                exibidasNaSessao.add(notif.id);
                sessionStorage.setItem(
                    "notificacoes_exibidas_ids",
                    JSON.stringify(Array.from(exibidasNaSessao))
                );

                criarToastNotificacao(notif);

                if (data.som_ativo && !tocouSom) {
                    tocarSomNotificacao();
                    tocouSom = true;
                }
            }
        } catch (err) {
            console.error("Erro ao buscar notificações:", err);
        }
    }

    checarNotificacoes();
    setInterval(checarNotificacoes, 15000);
});