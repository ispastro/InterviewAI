'use client';

import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowUpRight, Check, KeyRound, Plus, RefreshCw, Star, Trash2 } from 'lucide-react';
import {
  KEY_STATUS,
  keysApi,
  type AIProvider,
  type Credential,
  type ModelDiscovery,
} from '@/lib/practice-api';
import { Badge, Button, Card, ErrorNote, PageHeader, Spinner, errorMessage, focusRing } from '@/components/app/ui';

const FREE_TIER = new Set(['groq', 'gemini']);

export default function KeysPage() {
  const providers = useQuery({ queryKey: ['providers'], queryFn: keysApi.providers, staleTime: Infinity });
  const keys = useQuery({ queryKey: ['keys'], queryFn: keysApi.list });
  const [adding, setAdding] = useState(false);

  if (providers.isPending || keys.isPending) return <Spinner />;
  if (providers.isError || keys.isError) return <ErrorNote>{errorMessage(providers.error ?? keys.error)}</ErrorNote>;

  const names = new Map(providers.data.map((p) => [p.id, p.name]));
  const showForm = adding || keys.data.length === 0;

  return (
    <>
      <PageHeader
        title="AI key"
        subtitle="Interviews run on your own key. It’s encrypted and only used for your practice."
        action={
          !showForm && (
            <Button variant="secondary" icon={Plus} onClick={() => setAdding(true)}>
              Add another key
            </Button>
          )
        }
      />

      <div className="space-y-6">
        {keys.data.length > 0 && (
          <ul className="space-y-3">
            {keys.data.map((key) => (
              <KeyRow key={key.id} credential={key} providerName={names.get(key.provider) ?? key.provider} />
            ))}
          </ul>
        )}

        {showForm && (
          <AddKey
            providers={providers.data}
            isFirst={keys.data.length === 0}
            onDone={() => setAdding(false)}
            onCancel={keys.data.length > 0 ? () => setAdding(false) : undefined}
          />
        )}
      </div>
    </>
  );
}

function KeyRow({ credential: key, providerName }: { credential: Credential; providerName: string }) {
  const queryClient = useQueryClient();
  const refresh = () => queryClient.invalidateQueries({ queryKey: ['keys'] });
  const [confirmDelete, setConfirmDelete] = useState(false);

  const check = useMutation({ mutationFn: () => keysApi.check(key.id), onSettled: refresh });
  const makeDefault = useMutation({ mutationFn: () => keysApi.update(key.id, { is_default: true }), onSuccess: refresh });
  const remove = useMutation({ mutationFn: () => keysApi.remove(key.id), onSuccess: refresh });

  const status = KEY_STATUS[key.status];
  const error = check.error ?? makeDefault.error ?? remove.error;
  const message = check.data && !check.data.ok ? check.data.message : null;

  return (
    <li>
      <Card className="p-5">
        <div className="flex flex-wrap items-center gap-4">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-mist text-brand-deep">
            <KeyRound className="h-5 w-5" aria-hidden />
          </span>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <p className="font-semibold text-brand-ink">{providerName}</p>
              <Badge tone={status.tone}>
                {key.status === 'active' && <Check className="h-3 w-3" aria-hidden />}
                {status.label}
              </Badge>
              {key.is_default && <Badge tone="brand">Default</Badge>}
            </div>
            <p className="mt-0.5 truncate text-[13px] text-slate-500">
              <span className="font-mono">{key.key_hint}</span> · {key.model}
            </p>
          </div>
          <div className="flex items-center gap-1">
            {confirmDelete ? (
              <>
                <Button variant="ghost" size="sm" onClick={() => setConfirmDelete(false)} disabled={remove.isPending}>
                  Cancel
                </Button>
                <Button variant="danger" size="sm" icon={Trash2} loading={remove.isPending} onClick={() => remove.mutate()}>
                  Delete key
                </Button>
              </>
            ) : (
              <>
                {!key.is_default && (
                  <Button variant="ghost" size="sm" icon={Star} loading={makeDefault.isPending} onClick={() => makeDefault.mutate()}>
                    Make default
                  </Button>
                )}
                <Button variant="ghost" size="sm" icon={RefreshCw} loading={check.isPending} onClick={() => check.mutate()}>
                  Check
                </Button>
                <Button variant="ghost" size="sm" aria-label="Delete key" onClick={() => setConfirmDelete(true)}>
                  <Trash2 className="h-4 w-4" aria-hidden />
                </Button>
              </>
            )}
          </div>
        </div>
        {(message || (key.status !== 'active' && key.last_error)) && (
          <p className="mt-3 rounded-lg bg-amber-50 px-3 py-2 text-[13px] text-amber-800">{message ?? key.last_error}</p>
        )}
        {check.data?.ok && <p className="mt-3 text-[13px] text-emerald-700">Key works.</p>}
        {error && (
          <div className="mt-3">
            <ErrorNote>{errorMessage(error)}</ErrorNote>
          </div>
        )}
      </Card>
    </li>
  );
}

function AddKey({
  providers,
  isFirst,
  onDone,
  onCancel,
}: {
  providers: AIProvider[];
  isFirst: boolean;
  onDone: () => void;
  onCancel?: () => void;
}) {
  const queryClient = useQueryClient();
  const [providerId, setProviderId] = useState(() => (providers.some((p) => p.id === 'groq') ? 'groq' : providers[0]?.id));
  const [apiKey, setApiKey] = useState('');
  const [baseUrl, setBaseUrl] = useState('');
  const [model, setModel] = useState('');
  const [found, setFound] = useState<ModelDiscovery | null>(null);

  const provider = providers.find((p) => p.id === providerId);

  const discover = useMutation({
    mutationFn: () => keysApi.discoverModels(providerId, apiKey.trim(), baseUrl.trim() || undefined),
    onSuccess: (result) => {
      setFound(result);
      setModel(result.suggested_model ?? result.models[0]?.id ?? provider?.suggested_models[0] ?? '');
    },
  });
  const save = useMutation({
    mutationFn: () =>
      keysApi.save({
        provider: providerId,
        api_key: apiKey.trim(),
        base_url: baseUrl.trim() || null,
        model: model.trim(),
        make_default: isFirst,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['keys'] });
      onDone();
    },
  });

  const resetKey = () => {
    setFound(null);
    discover.reset();
    save.reset();
  };

  if (!provider) return null;
  const needsBaseUrl = provider.custom_base_url && !provider.default_base_url;
  const canCheck = apiKey.trim().length > 0 && (!needsBaseUrl || baseUrl.trim().length > 0);

  return (
    <Card className="p-5 sm:p-6">
      <p className="text-lg font-bold tracking-tight text-brand-ink">{isFirst ? 'Connect your AI' : 'Add a key'}</p>
      <p className="mt-0.5 text-[14px] text-slate-500">Pick a provider and paste a key. No key yet? Groq and Gemini are free.</p>

      <fieldset className="mt-5">
        <legend className="text-[13px] font-semibold text-slate-600">Provider</legend>
        <div className="mt-2 flex flex-wrap gap-2">
          {providers.map((p) => (
            <button
              key={p.id}
              type="button"
              aria-pressed={p.id === providerId}
              onClick={() => {
                setProviderId(p.id);
                setBaseUrl('');
                setModel('');
                resetKey();
              }}
              className={`inline-flex h-10 items-center gap-1.5 rounded-xl px-4 text-sm font-semibold transition ${focusRing} ${
                p.id === providerId
                  ? 'bg-brand-deep text-white'
                  : 'bg-white text-slate-600 ring-1 ring-brand-line hover:text-brand-ink hover:ring-slate-300'
              }`}
            >
              {p.name}
              {FREE_TIER.has(p.id) && (
                <span className={`rounded-full px-1.5 text-[10.5px] ${p.id === providerId ? 'bg-white/20' : 'bg-emerald-50 text-emerald-700'}`}>
                  Free
                </span>
              )}
            </button>
          ))}
        </div>
      </fieldset>

      <form
        className="mt-6 space-y-5"
        onSubmit={(e) => {
          e.preventDefault();
          if (found && model.trim()) save.mutate();
          else if (canCheck) discover.mutate();
        }}
      >
        {provider.custom_base_url && (
          <Field label="Server URL" hint={needsBaseUrl ? 'Any OpenAI-compatible server, e.g. http://localhost:11434/v1' : `Leave empty for ${provider.default_base_url}`}>
            <input
              type="url"
              value={baseUrl}
              onChange={(e) => {
                setBaseUrl(e.target.value);
                resetKey();
              }}
              placeholder={provider.default_base_url ?? 'https://…/v1'}
              className={inputClass}
            />
          </Field>
        )}

        <Field
          label="API key"
          aside={
            provider.key_url && (
              <a
                href={provider.key_url}
                target="_blank"
                rel="noreferrer"
                className={`inline-flex items-center gap-0.5 rounded text-[13px] font-semibold text-brand-text hover:text-brand-deep ${focusRing}`}
              >
                Get a {provider.name} key <ArrowUpRight className="h-3.5 w-3.5" aria-hidden />
              </a>
            )
          }
        >
          <input
            type="password"
            value={apiKey}
            onChange={(e) => {
              setApiKey(e.target.value);
              resetKey();
            }}
            placeholder={provider.key_prefix ? `${provider.key_prefix}…` : 'Paste your key'}
            autoComplete="off"
            spellCheck={false}
            className={`${inputClass} font-mono`}
          />
        </Field>

        {found && (
          <Field
            label="Model"
            hint={found.listing_available ? 'We picked a good default. Change it if you like.' : 'This key can’t list its models. Type the model name.'}
          >
            {found.listing_available && found.models.length > 0 ? (
              <select value={model} onChange={(e) => setModel(e.target.value)} className={inputClass}>
                {found.models.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name && m.name !== m.id ? `${m.name} (${m.id})` : m.id}
                  </option>
                ))}
              </select>
            ) : (
              <input
                value={model}
                onChange={(e) => setModel(e.target.value)}
                list="suggested-models"
                placeholder={provider.suggested_models[0] ?? 'model-name'}
                className={inputClass}
              />
            )}
            <datalist id="suggested-models">
              {provider.suggested_models.map((m) => (
                <option key={m} value={m} />
              ))}
            </datalist>
          </Field>
        )}

        {(discover.isError || save.isError) && <ErrorNote>{errorMessage(discover.error ?? save.error)}</ErrorNote>}

        <div className="flex flex-wrap items-center justify-end gap-2 pt-1">
          {onCancel && (
            <Button type="button" variant="ghost" onClick={onCancel}>
              Cancel
            </Button>
          )}
          {found ? (
            <Button type="submit" icon={Check} loading={save.isPending} disabled={!model.trim()}>
              Save key
            </Button>
          ) : (
            <Button type="submit" loading={discover.isPending} disabled={!canCheck}>
              Check key
            </Button>
          )}
        </div>
      </form>
    </Card>
  );
}

const inputClass = `block h-11 w-full rounded-xl border-0 bg-brand-surface px-4 text-[15px] text-brand-ink ring-1 ring-brand-line placeholder:text-slate-400 focus:bg-white focus:ring-2 focus:ring-brand ${focusRing}`;

function Field({
  label,
  hint,
  aside,
  children,
}: {
  label: string;
  hint?: string;
  aside?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <label className="block">
      <span className="mb-2 flex items-baseline justify-between gap-3">
        <span className="text-[13px] font-semibold text-slate-600">{label}</span>
        {aside}
      </span>
      {children}
      {hint && <span className="mt-1.5 block text-[12.5px] text-slate-500">{hint}</span>}
    </label>
  );
}
