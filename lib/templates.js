const registry = 'ghcr.io/wesleycamargo/devcontainer-template';

export const templates = [
  {
    id: 'ai-hermes-devbox',
    label: 'AI Hermes Devbox',
    hint: 'Prebuilt Hermes Agent, Webapp, browser and computer-use with development tools; shell-only image default.',
    image: `${registry}/ai-hermes-devbox-image:latest`,
  },
];

export function templateById(id) {
  return templates.find((template) => template.id === id);
}

export function devcontainerConfig(template) {
  if (!template) {
    throw new Error('A known devcontainer image must be selected.');
  }

  return {
    name: template.label,
    image: template.image,
  };
}
