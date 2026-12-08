<script lang="ts">
	import { onMount } from 'svelte';
	import heroBg from '$lib/assets/hero_bg.jpg';
	import type { VenueTelemetryReport } from '$lib/types/telemetry';

	let telemetry = $state<{
		machines_active: number;
		machines_total: number;
		astro_nodes: Array<{ node_id: string; current_game: string; status: string }>;
	} | null>(null);

	// Slot machine counter state
	let displayMachines = $state(0);
	let displayPrice = $state(0);
	let displayMinutes = $state(0);

	onMount(() => {
		fetch('/api/telemetry/machines')
			.then((r) => r.json())
			.then((d) => {
				telemetry = d as typeof telemetry;
			})
			.catch(console.error);

		const es = new EventSource('/api/v1/edge/stream?channels=venue');
		es.addEventListener('venue', (e) => {
			try {
				const report = JSON.parse((e as MessageEvent).data) as VenueTelemetryReport;
				const nodes = Array.isArray(report.nodes) ? report.nodes : [];
				telemetry = {
					machines_active: report.nodes_online ?? nodes.length,
					machines_total: telemetry?.machines_total ?? Math.max(36, nodes.length),
					astro_nodes: nodes.map((n) => {
						const mode =
							n.mode && typeof n.mode === 'object' ? (n.mode as Record<string, unknown>) : null;
						const playing = Boolean(mode?.playing || mode?.type === 'Managed');
						return {
							node_id: n.node_id,
							current_game: n.active_rom || n.active_core || 'IDLE',
							status: playing || (n.credits?.credits_available ?? 0) > 0 ? 'IN_USE' : 'AVAILABLE'
						};
					})
				};
			} catch {
				// Ignore malformed SSE payload
			}
		});

		// Slot machine roll: count up from 0 with rapid digit flicker
		let step = 0;
		const steps = 28;
		const interval = setInterval(() => {
			step++;
			if (step < steps) {
				displayMachines = Math.floor(Math.random() * 39);
				displayPrice = Math.floor(Math.random() * 9);
				displayMinutes = Math.floor(Math.random() * 9);
			} else {
				displayMachines = 32;
				displayPrice = 2;
				displayMinutes = 2;
				clearInterval(interval);
			}
		}, 55);

		return () => {
			es.close();
			clearInterval(interval);
		};
	});
</script>

<section
	class="relative flex min-h-[88vh] flex-col items-center justify-center overflow-hidden px-4 text-center"
>
	<!-- Hero Background -->
	<div class="absolute inset-0 z-[-1] bg-after-dark">
		<img
			src={heroBg}
			alt="Beercade Redfern Arcade Interior"
			class="h-full w-full scale-105 object-cover opacity-40 mix-blend-luminosity"
		/>
		<div
			class="absolute inset-0 bg-gradient-to-t from-after-dark via-after-dark/55 to-transparent"
		></div>
	</div>

	<!-- Glitch Hero Headline -->
	<h1
		class="glitch-text glow-neon-orange mb-4 font-mono text-4xl tracking-widest text-crema uppercase md:text-7xl"
		data-text="A PUB POSSESSED BY PINBALL"
	>
		A PUB POSSESSED BY PINBALL
	</h1>

	<p class="mb-8 max-w-2xl font-sans text-lg leading-relaxed text-crema/90 md:text-2xl">
		Sydney's premier arcade bar. Two minutes from Redfern Station.
	</p>

	<!-- Live Stats — Slot Machine Counters -->
	<div
		class="neon-border-cycle mb-10 grid w-full max-w-2xl grid-cols-3 gap-6 border border-gray-800 bg-after-dark/90 p-6 backdrop-blur-md md:gap-12"
	>
		<div>
			<div class="glow-neon-orange font-mono text-3xl font-bold text-high-score-orange md:text-4xl">
				{displayMachines}
			</div>
			<div class="font-mono text-xs text-crema/60 uppercase">MACHINES</div>
		</div>
		<div>
			<div class="glow-neon-green font-mono text-3xl font-bold text-neon-green md:text-4xl">
				${displayPrice}
			</div>
			<div class="font-mono text-xs text-crema/60 uppercase">A PLAY</div>
		</div>
		<div>
			<div class="glow-neon-cyan font-mono text-3xl font-bold text-neon-cyan md:text-4xl">
				{displayMinutes} MIN
			</div>
			<div class="font-mono text-xs text-crema/60 uppercase">FROM TRAIN</div>
		</div>
	</div>

	<!-- Door Policy Box -->
	<div
		class="box-glow-magenta mb-10 max-w-3xl rounded-sm border border-neon-magenta/50 bg-gray-950/90 p-6 text-left backdrop-blur-sm"
	>
		<h2
			class="glow-neon-magenta mb-2 font-mono text-sm font-bold tracking-wider text-neon-magenta uppercase"
		>
			DOOR POLICY
		</h2>
		<p class="font-sans text-xs leading-relaxed text-crema/80 md:text-sm">
			And the welcome's for everyone. Gay, straight, trans, non-binary, however you identify and
			whoever you walked in with; book with us and you'll get no second look you didn't come for. We
			take the welcome seriously even if we take almost nothing else seriously. The only crowd we've
			got no time for is wankers. That's the whole door policy.
		</p>
	</div>

	<div class="flex flex-wrap justify-center gap-6">
		<a
			href="/tokens"
			class="box-glow-orange scan-wipe bg-high-score-orange px-8 py-3.5 font-mono text-sm font-bold tracking-widest text-after-dark uppercase transition-all duration-300 hover:bg-crema"
		>
			BUY TOKENS ($5 OFFER)
		</a>
		<a
			href="/bookings"
			class="box-glow-cyan scan-wipe border-2 border-neon-cyan bg-transparent px-8 py-3.5 font-mono text-sm font-bold tracking-widest text-neon-cyan uppercase transition-all duration-300 hover:bg-neon-cyan hover:text-after-dark"
		>
			BOOK A FUNCTION
		</a>
	</div>
</section>

<!-- Live Telemetry & Quick Action Showcase -->
<section class="mx-auto mt-12 max-w-6xl border-t border-neon-cyan/20 px-4 py-16">
	<div class="grid grid-cols-1 gap-12 md:grid-cols-2">
		<div>
			<div class="mb-4 flex items-center justify-between">
				<h3 class="glow-neon-cyan font-mono text-2xl text-neon-cyan">LIVE ASTRO TELEMETRY</h3>
				<span
					class="glow-neon-green inline-flex items-center gap-1.5 font-mono text-xs text-neon-green"
				>
					<span class="h-2 w-2 animate-ping rounded-full bg-neon-green"></span> LIVE STREAM
				</span>
			</div>

			<div
				class="box-glow-cyan space-y-4 rounded-sm border border-neon-cyan/40 bg-black p-6 font-mono text-sm"
			>
				{#if telemetry}
					<div class="flex justify-between border-b border-gray-800 pb-3">
						<span class="text-gray-400">ACTIVE MACHINES:</span>
						<span class="glow-neon-green font-bold text-neon-green">
							{telemetry.machines_active} / {telemetry.machines_total}
						</span>
					</div>

					<div class="space-y-2">
						<div class="text-xs text-gray-500 uppercase">ASTRO Units In Action:</div>
						{#each telemetry.astro_nodes as node (node.node_id)}
							<div
								class="flex justify-between border border-gray-800 bg-gray-950 p-2 text-xs transition-colors hover:border-high-score-orange"
							>
								<span class="font-bold text-white">{node.node_id}</span>
								<span class="text-neon-magenta">{node.current_game}</span>
							</div>
						{/each}
					</div>

					<a
						href="/machines"
						class="glow-neon-cyan block pt-2 text-center text-xs text-neon-cyan uppercase hover:text-white"
					>
						VIEW ALL MACHINES &rarr;
					</a>
				{:else}
					<div class="flex h-32 animate-pulse items-center justify-center text-gray-500">
						CONNECTING TO BOSS TELEMETRY...
					</div>
				{/if}
			</div>
		</div>

		<div>
			<h3 class="glow-neon-magenta mb-4 font-mono text-2xl text-neon-magenta">FUNCTION BOOKINGS</h3>
			<div
				class="box-glow-magenta scan-wipe flex h-[230px] flex-col justify-between rounded-sm border border-neon-magenta/40 bg-black p-6 font-mono text-sm"
			>
				<div>
					<div class="mb-2 text-lg font-bold text-white">HOST YOUR SQUAD AT THE BK</div>
					<p class="text-xs leading-relaxed text-gray-400">
						Reserve Main Bar, Pinball Alley, or ASTRO Lounge. Lock in group exclusive sliders,
						woodfired pizzas, and discounted token packs.
					</p>
				</div>

				<a
					href="/bookings"
					class="w-full bg-neon-magenta py-3 text-center font-bold tracking-wider text-black uppercase transition-colors hover:bg-white"
				>
					BOOK AN EVENT NOW
				</a>
			</div>
		</div>
	</div>
</section>
