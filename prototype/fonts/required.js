/* SPDX-License-Identifier: MIT. Required local fonts gate browser measurements. */
(() => {
  'use strict';

  async function requireFonts(requests) {
    const controls = [...document.querySelectorAll('button, select, input, textarea')];
    const disabled = controls.map(control => control.disabled);
    controls.forEach(control => { control.disabled = true; });
    document.documentElement.dataset.fonts = 'loading';
    try {
      if (requests.length === 0) throw Error('Required font list is empty');
      const loaded = await Promise.all(requests.map(([font, sample]) => document.fonts.load(font, sample)));
      if (loaded.some(faces => faces.length === 0 || faces.some(face => face.status !== 'loaded'))) {
        throw Error('Required local font face unavailable');
      }
      await document.fonts.ready;
      document.documentElement.dataset.fonts = 'loaded';
      controls.forEach((control, index) => { control.disabled = disabled[index]; });
    } catch (error) {
      document.documentElement.dataset.fonts = 'error';
      let status = document.querySelector('#status, #run-status, #font-status');
      if (!status) {
        status = document.createElement('p');
        status.setAttribute('role', 'alert');
        document.body.append(status);
      }
      status.textContent = 'Ошибка загрузки шрифтов. Восстановите локальные ресурсы и обновите страницу.';
      throw error;
    }
  }

  window.SpaceFoxFonts = {require: requireFonts};
})();
