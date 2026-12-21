document.addEventListener("DOMContentLoaded", () => {

    const protocolo = window.location.protocol === "https:"
        ? "wss:"
        : "ws:";

    const socket = new WebSocket(
        `${protocolo}//${window.location.host}/ws/notificacoes/`
    );

    socket.onopen = () => {
    };

    socket.onmessage = (evento) => {

        const dados = JSON.parse(evento.data);

        mostrarNotificacao(dados.mensagem);
    };

    socket.onclose = () => {
    };

    socket.onerror = (erro) => {
    };


    function mostrarNotificacao(mensagem) {

        const notificacao = document.createElement("div");

        notificacao.className = "notificacao-tempo-real";

        notificacao.innerHTML = `
            <strong>🔔 Nova atividade</strong>
            <span>${mensagem}</span>
        `;

        document.body.appendChild(notificacao);

        setTimeout(() => {
            notificacao.classList.add("saindo");

            setTimeout(() => {
                notificacao.remove();
            }, 300);

        }, 5000);
    }

});