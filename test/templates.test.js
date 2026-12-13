import assert from 'node:assert/strict';
import test from 'node:test';
import { devcontainerConfig, templateById, templates } from '../lib/templates.js';

test('offers only the AI Hermes Devbox image', () => {
  assert.deepEqual(templates.map(({ id, image }) => ({ id, image })), [{
    id: 'ai-hermes-devbox',
    image: 'ghcr.io/wesleycamargo/devcontainer-template/ai-hermes-devbox-image:latest',
  }]);
});

test('does not resolve retired Devbox images', () => {
  assert.equal(templateById('ai-devbox'), undefined);
  assert.equal(templateById('ai-openhands-devbox'), undefined);
});

test('does not offer the retired Hermes v1 image', () => {
  assert.equal(templateById('ai-hermes-devbox-v1'), undefined);
});

test('builds a minimal valid image-based devcontainer configuration', () => {
  const template = templateById('ai-hermes-devbox');
  assert.deepEqual(devcontainerConfig(template), {
    name: 'AI Hermes Devbox',
    image: 'ghcr.io/wesleycamargo/devcontainer-template/ai-hermes-devbox-image:latest',
  });
  assert.throws(() => devcontainerConfig(), /known devcontainer image/);
});
