document.addEventListener('DOMContentLoaded', function() {
  const formulario = document.getElementById('formContato');
  const mensagemSucesso = document.getElementById('mensagemSucesso');

  if (!formulario) {
    console.log('❌ Formulário não encontrado');
    return;
  }

  formulario.addEventListener('submit', function(event) {
    event.preventDefault();

    const nome = document.getElementById('nome').value.trim();
    const email = document.getElementById('email').value.trim();

    if (!nome || !email) {
      alert('⚠️ Por favor, preencha seu nome e e-mail!');
      return;
    }

    if (mensagemSucesso) {
      mensagemSucesso.style.display = 'block';
    }
    
    alert('✅ Mensagem enviada com sucesso! Entraremos em contato em breve.');
    
    formulario.reset();
  });
});
