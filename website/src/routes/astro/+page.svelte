<script lang="ts">
	import { playClickSound, playCoinSound } from '$lib/audio';
	import astroHero from '$lib/assets/astro_hero.jpg';

	// Exactly 4 ASTRO Units
	let astroUnits = $state([
		{
			id: 'ASTRO-01',
			name: 'ASTRO Alpha',
			hardware: 'ASTRO Custom Arcade Hardware',
			core: 'fbneo',
			coreName: 'FinalBurn Neo (Arcade)',
			currentGame: 'Street Fighter II: Champion Edition',
			players: '2P Co-Op / VS',
			status: 'IN_USE',
			sessionSec: 642,
			fps: 60,
			tempC: 44.5,
			highScore: '980,500 (RYU)',
			videoUrl: '/videos/astro-01.mp4'
		},
		{
			id: 'ASTRO-02',
			name: 'ASTRO Bravo',
			hardware: 'ASTRO Custom Arcade Hardware',
			core: 'pcsx2',
			coreName: 'PCSX2 (PlayStation 2)',
			currentGame: 'Tekken 3',
			players: '2P Versus',
			status: 'AVAILABLE',
			sessionSec: 0,
			fps: 60,
			tempC: 39.2,
			highScore: 'STAGE 10 CLEAR',
			videoUrl: '/videos/astro-02.mp4'
		},
		{
			id: 'ASTRO-03',
			name: 'ASTRO Charlie',
			hardware: 'ASTRO Custom Arcade Hardware',
			core: 'mame2003_plus',
			coreName: 'MAME2003+ (Neo Geo / Arcade)',
			currentGame: 'Metal Slug 3',
			players: '2P Co-Op',
			status: 'IN_USE',
			sessionSec: 1480,
			fps: 60,
			tempC: 46.8,
			highScore: '1,450,200 (TARMA)',
			videoUrl: '/videos/astro-03.mp4'
		},
		{
			id: 'ASTRO-04',
			name: 'ASTRO Delta',
			hardware: 'ASTRO Custom Arcade Hardware',
			core: 'flycast',
			coreName: 'Flycast (Sega Dreamcast / NAOMI)',
			currentGame: 'Marvel vs. Capcom 2',
			players: '2P Versus',
			status: 'IN_USE',
			sessionSec: 810,
			fps: 60,
			tempC: 42.1,
			highScore: '56 WIN STREAK',
			videoUrl: '/videos/astro-04.mp4'
		}
	]);

	// Selected unit for live stream modal
	let activeStreamUnit = $state<(typeof astroUnits)[0] | null>(null);

	// Available games library search & filter
	let searchQuery = $state('');
	let selectedCoreFilter = $state('ALL');

	const gameLibrary = [
		{
			name: 'Street Fighter II: Champion Edition',
			core: 'FBNeo',
			genre: 'Fighting',
			players: 2,
			icon: '👊'
		},
		{ name: 'Tekken 3', core: 'PCSX2', genre: '3D Fighting', players: 2, icon: '⚡' },
		{ name: 'Metal Slug 3', core: 'MAME', genre: 'Run & Gun', players: 2, icon: '💥' },
		{ name: 'Marvel vs. Capcom 2', core: 'Flycast', genre: 'Fighting', players: 2, icon: '☄️' },
		{ name: 'Windjammers', core: 'FBNeo', genre: 'Sports Arcade', players: 2, icon: '🥏' },
		{ name: 'Garou: Mark of the Wolves', core: 'FBNeo', genre: 'Fighting', players: 2, icon: '🐺' },
		{
			name: 'Virtua Fighter 4 Evolution',
			core: 'Flycast',
			genre: '3D Fighting',
			players: 2,
			icon: '⛩️'
		},
		{ name: 'Pac-Man / Ms. Pac-Man', core: 'MAME', genre: 'Classic Maze', players: 2, icon: '🍒' },
		{ name: 'Capcom vs. SNK 2', core: 'Flycast', genre: 'Fighting', players: 2, icon: '🔥' },
		{ name: 'Soulcalibur II', core: 'PCSX2', genre: '3D Fighting', players: 2, icon: '⚔️' }
	];

	let filteredGames = $derived(
		gameLibrary.filter((game) => {
			const matchesSearch =
				game.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
				game.genre.toLowerCase().includes(searchQuery.toLowerCase());
			const matchesCore = selectedCoreFilter === 'ALL' || game.core === selectedCoreFilter;
			return matchesSearch && matchesCore;
		})
	);

	function openStream(unit: (typeof astroUnits)[0]) {
		playCoinSound();
		activeStreamUnit = unit;
	}

	function closeStream() {
		playClickSound();
		activeStreamUnit = null;
	}
</script>

<svelte:head>
	<title>4x ASTRO UNITS & LIVE GAMEPLAY STREAMS | BEERCADE REDFERN</title>
</svelte:head>

<div class="mx-auto max-w-6xl px-4 py-12 text-crema">
	<!-- Hero Image Banner -->
	<div class="relative mb-10 h-56 overflow-hidden rounded-sm md:h-80">
		<img
			src={astroHero}
			alt="ASTRO Arcade Units Live Stream"
			class="vhs-video h-full w-full object-cover object-center"
		/>
		<div
			class="absolute inset-0 bg-gradient-to-t from-after-dark via-after-dark/30 to-transparent"
		></div>
		<div class="absolute inset-0 flex flex-col justify-end p-8">
			<div
				class="box-glow-orange mb-3 inline-block w-fit border border-high-score-orange bg-high-score-orange/20 px-4 py-1 font-mono text-xs font-bold tracking-widest text-high-score-orange uppercase"
			>
				4x ASTRO UNITS ONLINE
			</div>
			<h1
				class="glitch-text glow-neon-orange font-mono text-4xl font-bold tracking-widest text-high-score-orange uppercase md:text-6xl"
				data-text="ASTRO UNITS &amp; LIVE STREAMS"
			>
				ASTRO UNITS &amp; LIVE STREAMS
			</h1>
			<p class="mt-2 max-w-2xl font-sans text-lg text-crema/80">
				Click any ASTRO unit card below to launch the live video stream!
			</p>
		</div>
	</div>

	<!-- 4 ASTRO Unit Boxes Grid -->
	<div class="mb-16 grid grid-cols-1 gap-8 md:grid-cols-2">
		{#each astroUnits as unit (unit.id)}
			<button
				onclick={() => openStream(unit)}
				class="scan-wipe neon-border-cycle group relative cursor-pointer overflow-hidden rounded-sm border-2 border-gray-800 bg-after-dark p-6 text-left transition-all duration-300 active:scale-98"
			>
				<!-- Real Streaming Video Gameplay Background Loop (VHS Warp) -->
				<div
					class="vhs-tear absolute inset-0 z-0 overflow-hidden opacity-30 transition-opacity group-hover:opacity-55"
				>
					<video
						src={unit.videoUrl}
						autoplay
						loop
						muted
						playsinline
						class="vhs-video h-full w-full scale-110 object-cover"
					></video>
					<div class="absolute inset-0 bg-after-dark/55 mix-blend-multiply"></div>
				</div>

				<div class="relative z-10 mb-4 flex items-start justify-between">
					<div>
						<span class="glow-neon-cyan font-mono text-xs font-bold tracking-widest text-neon-cyan">
							{unit.hardware}
						</span>
						<h2
							class="font-mono text-2xl font-bold text-crema transition-colors group-hover:text-high-score-orange"
						>
							{unit.id} • {unit.name}
						</h2>
					</div>

					<span
						class="rounded px-3 py-1 font-mono text-xs font-bold uppercase {unit.status === 'IN_USE'
							? 'glow-neon-orange animate-pulse bg-high-score-orange text-after-dark'
							: 'glow-neon-green bg-neon-green text-after-dark'}"
					>
						{unit.status === 'IN_USE' ? '● LIVE PLAYING' : '● AVAILABLE'}
					</span>
				</div>

				<!-- Live Game Display Card -->
				<div
					class="relative z-10 mb-4 rounded border border-gray-800 bg-after-dark/90 p-4 backdrop-blur-sm"
				>
					<div class="mb-1 font-mono text-xs text-crema/60 uppercase">CURRENT GAMEPLAY:</div>
					<div class="glow-neon-orange mb-2 font-mono text-lg font-bold text-high-score-orange">
						{unit.currentGame}
					</div>
					<div class="flex justify-between font-mono text-xs text-crema/80">
						<span>
							CORE: <strong class="glow-neon-cyan text-neon-cyan">{unit.coreName}</strong>
						</span>
						<span>PLAYERS: <strong class="text-crema">{unit.players}</strong></span>
					</div>
				</div>

				<!-- Real-time Hardware Telemetry Bar -->
				<div
					class="relative z-10 flex items-center justify-between border-t border-gray-800 pt-2 font-mono text-xs text-crema/60"
				>
					<span>FPS: <strong class="glow-neon-green text-neon-green">{unit.fps} FPS</strong></span>
					<span>TEMP: <strong class="glow-neon-cyan text-neon-cyan">{unit.tempC}°C</strong></span>
					<span
						class="glow-neon-magenta font-bold text-neon-magenta transition-transform group-hover:translate-x-1"
					>
						▶ WATCH STREAM &rarr;
					</span>
				</div>
			</button>
		{/each}
	</div>

	<!-- Available Games Library Section -->
	<div class="rounded-sm border border-gray-800 bg-after-dark p-8">
		<div class="mb-8 flex flex-col items-center justify-between gap-4 md:flex-row">
			<div>
				<h2 class="font-mono text-2xl font-bold tracking-wider text-high-score-orange uppercase">
					ASTRO GAMES LIBRARY
				</h2>
				<p class="font-mono text-xs text-crema/60">Available across all 4 ASTRO stations</p>
			</div>

			<!-- Search & Filters -->
			<div class="flex w-full flex-wrap items-center gap-3 md:w-auto">
				<input
					type="text"
					bind:value={searchQuery}
					placeholder="Search games or genre..."
					class="w-full border border-gray-800 bg-black p-2 font-mono text-xs text-crema outline-none focus:border-high-score-orange md:w-64"
				/>

				<div class="flex gap-1 font-mono text-xs">
					{#each ['ALL', 'FBNeo', 'PCSX2', 'Flycast', 'MAME'] as coreFilter (coreFilter)}
						<button
							onclick={() => {
								playClickSound();
								selectedCoreFilter = coreFilter;
							}}
							class="cursor-pointer border px-3 py-1.5 text-[11px] uppercase transition-colors {selectedCoreFilter ===
							coreFilter
								? 'border-high-score-orange bg-high-score-orange font-bold text-after-dark'
								: 'border-gray-800 bg-black text-crema/60'}"
						>
							{coreFilter}
						</button>
					{/each}
				</div>
			</div>
		</div>

		<!-- Games Roster Cards -->
		<div class="grid grid-cols-1 gap-4 sm:grid-cols-2 md:grid-cols-3">
			{#each filteredGames as game (game.name)}
				<div
					class="flex items-center gap-4 rounded-sm border border-gray-800 bg-black p-4 transition-colors hover:border-high-score-orange"
				>
					<div class="rounded border border-gray-800 bg-gray-900 p-2 text-3xl">{game.icon}</div>
					<div class="font-mono">
						<div class="text-sm font-bold text-crema">{game.name}</div>
						<div class="text-xs text-high-score-orange">
							{game.genre} • <span class="text-crema/60">{game.core}</span>
						</div>
					</div>
				</div>
			{/each}
		</div>
	</div>
</div>

<!-- Fullscreen Live ASTRO Gameplay Stream Modal -->
{#if activeStreamUnit}
	<div
		class="fixed inset-0 z-[200] flex items-center justify-center bg-black/95 p-4 backdrop-blur-md"
	>
		<div
			class="relative w-full max-w-4xl rounded-sm border-2 border-high-score-orange bg-after-dark p-6 text-crema shadow-[0_0_50px_rgba(255,95,31,0.5)]"
		>
			<div class="mb-4 flex items-center justify-between border-b border-gray-800 pb-3">
				<div class="flex items-center gap-3">
					<span class="h-3 w-3 animate-ping rounded-full bg-neon-green"></span>
					<span class="font-mono text-lg font-bold text-high-score-orange">
						LIVE WEBRTC HARDWARE FEED: {activeStreamUnit.id} ({activeStreamUnit.name})
					</span>
				</div>
				<button
					onclick={closeStream}
					class="cursor-pointer border border-gray-800 px-3 py-1 font-mono text-xs font-bold text-crema/70 hover:border-high-score-orange hover:text-crema"
				>
					✕ CLOSE STREAM
				</button>
			</div>

			<!-- Real Gameplay Video Stream Container (VHS Warp) -->
			<div
				class="vhs-tear box-glow-orange relative mb-4 flex aspect-video items-center justify-center overflow-hidden border-2 border-high-score-orange bg-black"
			>
				<video
					src={activeStreamUnit.videoUrl}
					autoplay
					loop
					muted
					playsinline
					class="vhs-video h-full w-full object-cover"
				></video>

				<!-- Overlay HUD Telemetry -->
				<div
					class="glow-neon-green absolute top-4 left-4 border border-neon-green bg-after-dark/90 p-2 font-mono text-xs font-bold text-neon-green"
				>
					LIVE: {activeStreamUnit.currentGame} ({activeStreamUnit.coreName})
				</div>

				<div
					class="glow-neon-cyan absolute right-4 bottom-4 flex gap-4 border border-neon-cyan bg-after-dark/90 p-2 font-mono text-xs font-bold text-neon-cyan"
				>
					<span>FPS: 60.0</span>
					<span>LATENCY: 12ms</span>
					<span>ENCODER: ASTRO VPU H.264</span>
				</div>
			</div>

			<div class="grid grid-cols-1 gap-4 font-mono text-xs md:grid-cols-2">
				<div class="border border-gray-800 bg-black p-3">
					<div class="mb-1 font-bold text-high-score-orange">PLAYER 1 TELEMETRY</div>
					<div class="text-crema/60">STICK: NEUTRAL • BUTTONS: A+B ACTIVE</div>
				</div>
				<div class="border border-gray-800 bg-black p-3">
					<div class="mb-1 font-bold text-neon-magenta">PLAYER 2 TELEMETRY</div>
					<div class="text-crema/60">STICK: RIGHT • BUTTONS: C ACTIVE</div>
				</div>
			</div>
		</div>
	</div>
{/if}
