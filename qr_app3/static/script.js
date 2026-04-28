let escaneado = false;

function validarQR(data) {
    if (escaneado) return; // evita spam
    escaneado = true;

    fetch("/validar", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ qr: data })
    })
    .then(res => res.json())
    .then(res => {
        resultado.innerText = res.mensaje;

        if (res.status === "OK") {
            luz.className = "luz verde";
        } else {
            luz.className = "luz rojo";
        }

        // permitir otro escaneo tras 3 segundos
        setTimeout(() => {
            escaneado = false;
            resultado.innerText = "Esperando escaneo...";
            luz.className = "luz";
        }, 3000);
    });
}