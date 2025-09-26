let data = {};

fetch('data.json')
  .then(response => response.json())
  .then(json => {
    data = json;
    const brands = Object.keys(data);
    const brandSelect = document.getElementById('brand');
    brands.forEach(brand => {
      const option = document.createElement('option');
      option.value = brand;
      option.textContent = brand;
      brandSelect.appendChild(option);
    });
  });

function analyze() {
  const brand = document.getElementById('brand').value;
  const model = document.getElementById('model').value.trim();
  const resultDiv = document.getElementById('result');

  if (data[brand] && data[brand][model]) {
    const info = data[brand][model];
    resultDiv.innerHTML = `<strong>Compatível:</strong> ${info.compatibilidade}<br><strong>Notas:</strong> ${info.notas}`;
  } else {
    resultDiv.textContent = 'Modelo não encontrado na base de dados.';
  }
}
