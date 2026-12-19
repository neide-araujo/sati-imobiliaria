const API_IMOVEIS_URL = "https://sati-imobiliaria-3.onrender.com";

// =====================================================
// BUSCAR IMÓVEIS
// =====================================================
async function buscarImoveis() {
    const resposta = await fetch(`${API_IMOVEIS_URL}/imoveis`);

    if (!resposta.ok) {
        throw new Error('Erro ao buscar imóveis.');
    }

    const imoveis = await resposta.json();s

    if (!Array.isArray(imoveis)) {
        throw new Error('A API não retornou uma lista de imóveis.');
    }

    return imoveis;
}

// =====================================================
// FORMATAR PREÇO
// =====================================================
function formatarPreco(preco) {
    const valor = Number(preco);

    if (preco === null || preco === undefined || preco === '' || isNaN(valor)) {
        return 'Consulte o valor';
    }

    return valor.toLocaleString('pt-BR', {
        style: 'currency',
        currency: 'BRL'
    });
}

// =====================================================
// IDENTIFICAR O ENDEREÇO DAS FOTOS
// =====================================================
function extrairUrlFoto(foto) {
    if (typeof foto === 'string') {
        return foto.trim();
    }

    if (foto && typeof foto === 'object') {
        return (
            foto.url ||
            foto.display_url ||
            foto.image?.url ||
            foto.data?.url ||
            ''
        );
    }

    return '';
}

// =====================================================
// ORGANIZAR AS FOTOS DO IMÓVEL
// =====================================================
function normalizarFotos(imovel) {
    let fotos = imovel?.fotos;

    if (typeof fotos === 'string') {
        try {
            fotos = JSON.parse(fotos);
        } catch {
            fotos = [fotos];
        }
    }

    if (!Array.isArray(fotos)) {
        fotos = fotos ? [fotos] : [];
    }

    fotos = fotos
        .map(extrairUrlFoto)
        .filter(foto => foto !== '');

    if (fotos.length === 0 && imovel?.caminho) {
        fotos.push(extrairUrlFoto(imovel.caminho));
    }

    if (fotos.length === 0 && imovel?.foto) {
        fotos.push(extrairUrlFoto(imovel.foto));
    }

    return fotos.filter(foto => foto !== '');
}

// =====================================================
// MONTAR O CAMINHO DA FOTO
// =====================================================
function resolverCaminhoFoto(foto) {
    if (!foto) {
        return '';
    }

    if (/^(https?:\/\/|data:|blob:)/i.test(foto)) {
        return foto;
    }

    if (foto.startsWith('img/') || foto.startsWith('./')) {
        return foto;
    }

    if (foto.startsWith('/')) {
        return `${API_IMOVEIS_URL}${foto}`;
    }

    return `${API_IMOVEIS_URL}/${foto}`;
}

// =====================================================
// CARREGAR IMÓVEIS NA PÁGINA INICIAL
// =====================================================
async function carregarImoveisHome() {
    const container = document.getElementById('cardsImoveis');

    if (!container) {
        return;
    }

    try {
        const imoveis = await buscarImoveis();
        container.innerHTML = '';

        imoveis.forEach(imovel => {
            const fotos = normalizarFotos(imovel);
            const foto = fotos.length > 0
                ? resolverCaminhoFoto(fotos[0])
                : 'img/casa-1.jpg';

            const card = document.createElement('div');
            card.className = 'card';

            card.innerHTML = `
                <img src="${foto}" alt="${imovel.titulo || 'Imóvel'}">
                <div class="card-conteudo">
                    <span class="tipo-imovel">${imovel.tipo || ''}</span>
                    <h3>${imovel.titulo || 'Sem título'}</h3>
                    <p>${imovel.descricao || 'Descrição não informada.'}</p>
                    <div class="detalhes">
                        <span>${imovel.quartos || 0} Quartos</span>
                        <span>${imovel.banheiros || 0} Banheiros</span>
                        <span>${imovel.vagas || 0} Vagas</span>
                    </div>
                    <strong class="preco">${formatarPreco(imovel.preco)}</strong>
                    <a href="detalhes.html?id=${encodeURIComponent(imovel.id)}" class="botao">
                        Ver o imóvel
                    </a>
                </div>
            `;

            container.appendChild(card);
        });
    } catch (erro) {
        console.error('Erro ao carregar imóveis na página inicial:', erro);
    }
}

// =====================================================
// CARREGAR DETALHES DO IMÓVEL
// =====================================================
async function carregarDetalhesImovel() {
    const parametros = new URLSearchParams(window.location.search);
    const id = parametros.get('id');

    const fotoPrincipal = document.getElementById('fotoPrincipal');
    const listaMiniaturas = document.getElementById('listaMiniaturas');
    const modalFoto = document.getElementById('modalFoto');
    const fotoZoom = document.getElementById('fotoZoom');
    const fecharModal = document.getElementById('fecharModal');
    const fotoAnterior = document.getElementById('fotoAnterior');
    const proximaFoto = document.getElementById('proximaFoto');

    let indiceFotoAtual = 0;

    if (!id) {
        return;
    }

    try {
        const imoveis = await buscarImoveis();
        console.log('IMÓVEIS RECEBIDOS PELA FUNÇÃO:', imoveis);
        console.log('ID PROCURADO:', id);
        const imovel = imoveis.find(item => String(item.id) === String(id));

        if (!imovel) {
            console.log('Imóvel não encontrado.');
            return;
        }

        // PREENCHER AS INFORMAÇÕES DO IMÓVEL
        const elTitulo = document.getElementById('tituloImovel');
        const elTipo = document.getElementById('tipoImovel');
        const elDescricao = document.getElementById('descricaoImovel');
        const elQuartos = document.getElementById('quartosImovel');
        const elBanheiros = document.getElementById('banheirosImovel');
        const elVagas = document.getElementById('vagasImovel');
        const elPreco = document.getElementById('precoImovel');

        if (elTitulo) elTitulo.textContent = imovel.titulo || 'Detalhes do imóvel';
        if (elTipo) elTipo.textContent = imovel.tipo || '';
        if (elDescricao) elDescricao.textContent = imovel.descricao || 'Entre em contato para mais informações.';
        if (elQuartos) elQuartos.textContent = imovel.quartos || 0;
        if (elBanheiros) elBanheiros.textContent = imovel.banheiros || 0;
        if (elVagas) elVagas.textContent = imovel.vagas || 0;
        if (elPreco) elPreco.textContent = formatarPreco(imovel.preco);

        // =====================================================
        // NARRAÇÃO DA DESCRIÇÃO DO IMÓVEL
        // =====================================================
        const botaoOuvir = document.getElementById('ouvirDescricao');
        const botaoParar = document.getElementById('pararDescricao');

        if (botaoOuvir) {
            botaoOuvir.addEventListener('click', () => {
                if (!('speechSynthesis' in window)) {
                    alert('Seu navegador não oferece suporte à narração.');
                    return;
                }

                window.speechSynthesis.cancel();

                const texto = `
                    Imóvel: ${imovel.titulo || 'Não informado'}.
                    Tipo: ${imovel.tipo || 'Não informado'}.
                    Descrição: ${imovel.descricao || 'Entre em contato para mais informações.'}.
                    Quartos: ${imovel.quartos || 0}.
                    Banheiros: ${imovel.banheiros || 0}.
                    Vagas: ${imovel.vagas || 0}.
                    Preço: ${elPreco ? elPreco.textContent : 'Consulte o valor'}.
                `;

                const fala = new SpeechSynthesisUtterance(texto);
                fala.lang = 'pt-BR';
                fala.rate = 0.95;
                fala.pitch = 1;

                window.speechSynthesis.speak(fala);
            });
        }

        if (botaoParar) {
            botaoParar.addEventListener('click', () => {
                window.speechSynthesis.cancel();
            });
        }

        // =====================================================
        // GALERIA DE FOTOS E MODAL
        // =====================================================
        const fotos = normalizarFotos(imovel);

        function caminhoFoto(indice) {
            const foto = fotos[indice];
            if (!foto) return '';
            return resolverCaminhoFoto(foto);
        }

        function mostrarFoto(indice) {
            if (!fotos.length || !fotoPrincipal) return;
            indiceFotoAtual = (indice + fotos.length) % fotos.length;
            fotoPrincipal.src = caminhoFoto(indiceFotoAtual);
            fotoPrincipal.alt = `${imovel.titulo || 'Imóvel'} - Foto ${indiceFotoAtual + 1}`;
        }

        if (listaMiniaturas) {
            listaMiniaturas.innerHTML = '';
            fotos.forEach((foto, indice) => {
                const miniatura = document.createElement('img');
                miniatura.src = caminhoFoto(indice);
                miniatura.alt = `${imovel.titulo || 'Imóvel'} - Foto ${indice + 1}`;
                miniatura.className = 'miniatura-imovel';

                miniatura.addEventListener('click', () => {
                    mostrarFoto(indice);
                });

                listaMiniaturas.appendChild(miniatura);
            });
        }

        mostrarFoto(0);

        if (fotoPrincipal && modalFoto && fotoZoom) {
            fotoPrincipal.addEventListener('click', () => {
                modalFoto.classList.add('ativo');
                fotoZoom.src = caminhoFoto(indiceFotoAtual);
                document.body.style.overflow = 'hidden';
            });
        }

        if (fotoAnterior) {
            fotoAnterior.addEventListener('click', () => {
                const novoIndice = (indiceFotoAtual - 1 + fotos.length) % fotos.length;
                mostrarFoto(novoIndice);
                if (fotoZoom) {
                    fotoZoom.src = caminhoFoto(novoIndice);
                }
            });
        }

        if (proximaFoto) {
            proximaFoto.addEventListener('click', () => {
                const novoIndice = (indiceFotoAtual + 1) % fotos.length;
                mostrarFoto(novoIndice);
                if (fotoZoom) {
                    fotoZoom.src = caminhoFoto(novoIndice);
                }
            });
        }

        function fecharModalFoto() {
            if (!modalFoto) return;
            modalFoto.classList.remove('ativo');
            document.body.style.overflow = '';
        }

        if (fecharModal) {
            fecharModal.addEventListener('click', fecharModalFoto);
        }

        if (modalFoto) {
            modalFoto.addEventListener('click', (evento) => {
                if (evento.target === modalFoto) {
                    fecharModalFoto();
                }
            });
        }

        document.addEventListener('keydown', (evento) => {
            if (!modalFoto || !modalFoto.classList.contains('ativo')) return;

            if (evento.key === 'Escape') fecharModalFoto();
            if (evento.key === 'ArrowLeft' && fotoAnterior) fotoAnterior.click();
            if (evento.key === 'ArrowRight' && proximaFoto) proximaFoto.click();
        });

    } catch (erro) {
        console.error('Erro ao carregar detalhes do imóvel:', erro);
    }
}

// =====================================================
// INICIALIZAÇÃO AUTOMÁTICA
// =====================================================
document.addEventListener('DOMContentLoaded', () => {
    carregarImoveisHome();
    carregarDetalhesImovel();
});