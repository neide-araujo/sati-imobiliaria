const API_IMOVEIS_URL = 'https://sati-imobiliaria-3.onrender.com';

// =====================================================
// BUSCAR IMÓVEIS
// =====================================================

async function buscarImoveis() {
    const resposta = await fetch(`${API_IMOVEIS_URL}/imoveis`);

    if (!resposta.ok) {
        throw new Error('Erro ao buscar imóveis.');
    }

    const imoveis = await resposta.json();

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

    // Caso o banco retorne as fotos como texto JSON
    if (typeof fotos === 'string') {
        try {
            fotos = JSON.parse(fotos);
        } catch {
            // Se for uma URL simples, transforma em lista
            fotos = [fotos];
        }
    }

    if (!Array.isArray(fotos)) {
        fotos = fotos ? [fotos] : [];
    }

    fotos = fotos
        .map(extrairUrlFoto)
        .filter(foto => foto !== '');

    // Tenta usar os campos antigos se não houver fotos na lista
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

    // Fotos hospedadas no ImgBB ou em outro servidor
    if (/^(https?:\/\/|data:|blob:)/i.test(foto)) {
        return foto;
    }

    // Fotos que já estão dentro do projeto
    if (foto.startsWith('img/') || foto.startsWith('./')) {
        return foto;
    }

    // Fotos armazenadas no servidor do backend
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
                <img
                    src="${foto}"
                    alt="${imovel.titulo || 'Imóvel'}"
                >

                <div class="card-conteudo">

                    <span class="tipo-imovel">
                        ${imovel.tipo || ''}
                    </span>

                    <h3>
                        ${imovel.titulo || 'Sem título'}
                    </h3>

                    <p>
                        ${imovel.descricao || 'Descrição não informada.'}
                    </p>

                    <div class="detalhes">

                        <span>
                            ${imovel.quartos || 0}
                            Quartos
                        </span>

                        <span>
                            ${imovel.banheiros || 0}
                            Banheiros
                        </span>

                        <span>
                            ${imovel.vagas || 0}
                            Vagas
                        </span>

                    </div>

                    <strong class="preco">
                        ${formatarPreco(imovel.preco)}
                    </strong>

                    <a
                        href="imoveis.html?id=${encodeURIComponent(imovel.id)}"
                        class="botao"
                    >
                        Ver o imóvel
                    </a>

                </div>
            `;

            container.appendChild(card);

        });

    } catch (erro) {

        console.error(
            'Erro ao carregar imóveis na página inicial:',
            erro
        );

    }
}


// =====================================================
// CARREGAR DETALHES DO IMÓVEL
// =====================================================

async function carregarDetalhesImovel() {

    const parametros = new URLSearchParams(window.location.search);
    const id = parametros.get('id');

    // Se não existe ID, não é a página de detalhes
    if (!id) {
        return;
    }

    try {

        const imoveis = await buscarImoveis();

        const imovel = imoveis.find(
            item => String(item.id) === String(id)
        );

        // Verificar se o imóvel foi encontrado
        if (!imovel) {
            console.log('Imóvel não encontrado.');
            return;
        }

        console.log('Imóvel completo:', imovel);

        // Organizar as fotos recebidas
        const fotos = normalizarFotos(imovel);

        console.log('Fotos encontradas:', fotos);

        // =================================================
        // PEGAR ELEMENTOS DA PÁGINA
        // =================================================

        const tipo = document.getElementById('tipoImovel');
        const titulo = document.getElementById('tituloImovel');
        const descricao = document.getElementById('descricaoImovel');

        const quartos = document.getElementById('quartosImovel');
        const banheiros = document.getElementById('banheirosImovel');
        const vagas = document.getElementById('vagasImovel');

        const preco = document.getElementById('precoImovel');

        const fotoPrincipal = document.getElementById('fotoPrincipal');
        const listaMiniaturas = document.getElementById('listaMiniaturas');
        console.log('URL da primeira foto:', fotos[0]);
        console.log('URL resolvida:', resolverCaminhoFoto(fotos[0]));

        // =================================================
        // PREENCHER INFORMAÇÕES DO IMÓVEL
        // =================================================

        if (tipo) {
            tipo.textContent = imovel.tipo || '';
        }

        if (titulo) {
            titulo.textContent = imovel.titulo || 'Sem título';
        }

        if (descricao) {
            descricao.textContent =
                imovel.descricao || 'Descrição não informada';
        }

        if (quartos) {
            quartos.textContent = imovel.quartos || 0;
        }

        if (banheiros) {
            banheiros.textContent = imovel.banheiros || 0;
        }

        if (vagas) {
            vagas.textContent = imovel.vagas || 0;
        }

        if (preco) {
            preco.textContent = formatarPreco(imovel.preco);
        }

        // =================================================
        // VERIFICAR SE EXISTEM FOTOS
        // =================================================

        if (fotos.length === 0) {

            console.log('Este imóvel não possui fotos.');

            if (fotoPrincipal) {
                fotoPrincipal.src = 'img/casa-1.jpg';
            }

            if (listaMiniaturas) {
                listaMiniaturas.innerHTML = '';
            }

            return;
        }

        // =================================================
        // VARIÁVEIS DA GALERIA
        // =================================================

        let indiceFotoAtual = 0;

        // =================================================
        // ELEMENTOS DO MODAL
        // =================================================

        const modalFoto = document.getElementById('modalFoto');
        const fotoZoom = document.getElementById('fotoZoom');

        const fecharModal = document.getElementById('fecharModal');
        const fotoAnterior = document.getElementById('fotoAnterior');
        const proximaFoto = document.getElementById('proximaFoto');

        // =================================================
        // CAMINHO DA FOTO
        // =================================================

        function caminhoFoto(indice) {

            const foto = fotos[indice];

            if (!foto) {
                return '';
            }

            return resolverCaminhoFoto(foto);
        }

        // =================================================
        // MOSTRAR FOTO PRINCIPAL
        // =================================================

        function mostrarFoto(indice) {

            if (!fotos.length) {
                return;
            }

            indiceFotoAtual = indice;

            if (fotoPrincipal) {

                fotoPrincipal.src = caminhoFoto(indiceFotoAtual);

                fotoPrincipal.alt =
                    `${imovel.titulo || 'Imóvel'} - Foto ${indiceFotoAtual + 1}`;
            }

        }

        // =================================================
        // ABRIR FOTO AMPLIADA
        // =================================================

        function abrirFotoAmpliada() {

            if (!modalFoto || !fotoZoom) {
                return;
            }

            fotoZoom.src = caminhoFoto(indiceFotoAtual);

            fotoZoom.alt =
                `${imovel.titulo || 'Imóvel'} - Foto ${indiceFotoAtual + 1}`;

            modalFoto.classList.add('ativo');

            document.body.style.overflow = 'hidden';
        }

        // =================================================
        // CRIAR MINIATURAS
        // =================================================

        if (listaMiniaturas) {

            listaMiniaturas.innerHTML = '';

            fotos.forEach((foto, indice) => {

                const miniatura = document.createElement('img');

                miniatura.src = caminhoFoto(indice);

                miniatura.alt =
                    `${imovel.titulo || 'Imóvel'} - Foto ${indice + 1}`;

                miniatura.className = 'miniatura-imovel';

                miniatura.addEventListener('click', () => {

                    mostrarFoto(indice);

                });

                listaMiniaturas.appendChild(miniatura);

            });

        }

        // Mostrar a primeira foto
        mostrarFoto(0);

        // =================================================
        // CLICAR NA FOTO PRINCIPAL
        // =================================================

        if (fotoPrincipal && modalFoto && fotoZoom) {

            fotoPrincipal.addEventListener('click', () => {

                abrirFotoAmpliada();

            });

        }

        // =================================================
        // FECHAR FOTO AMPLIADA
        // =================================================

        function fecharZoom() {

            if (modalFoto) {

                modalFoto.classList.remove('ativo');

                document.body.style.overflow = '';

            }

        }

        if (fecharModal) {

            fecharModal.addEventListener('click', fecharZoom);

        }

        if (modalFoto) {

            modalFoto.addEventListener('click', evento => {

                if (evento.target === modalFoto) {
                    fecharZoom();
                }

            });

        }

        // =================================================
        // FOTO ANTERIOR
        // =================================================

        if (fotoAnterior) {

            fotoAnterior.addEventListener('click', evento => {

                evento.stopPropagation();

                indiceFotoAtual--;

                if (indiceFotoAtual < 0) {
                    indiceFotoAtual = fotos.length - 1;
                }

                if (fotoZoom) {
                    fotoZoom.src = caminhoFoto(indiceFotoAtual);
                }

                mostrarFoto(indiceFotoAtual);

            });

        }

        // =================================================
        // PRÓXIMA FOTO
        // =================================================

        if (proximaFoto) {

            proximaFoto.addEventListener('click', evento => {

                evento.stopPropagation();

                indiceFotoAtual++;

                if (indiceFotoAtual >= fotos.length) {
                    indiceFotoAtual = 0;
                }

                if (fotoZoom) {
                    fotoZoom.src = caminhoFoto(indiceFotoAtual);
                }

                mostrarFoto(indiceFotoAtual);

            });

        }

    } catch (erro) {

        console.error(
            'Erro ao carregar detalhes do imóvel:',
            erro
        );

    }

}


// =====================================================
// INICIAR AS FUNÇÕES NAS PÁGINAS
// =====================================================

function iniciarSiteImoveis() {

    carregarImoveisHome();

    carregarDetalhesImovel();

}

if (document.readyState === 'loading') {

    document.addEventListener(
        'DOMContentLoaded',
        iniciarSiteImoveis
    );

} else {

    iniciarSiteImoveis();

}
