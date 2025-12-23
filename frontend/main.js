// Configuration et variables globales

let currentMood = null;
let breathingActive = false;
let zenGardenActive = false;
let chatMessages = [];
let moodHistory = JSON.parse(localStorage.getItem('moodHistory')) || [];
let spheresActive = false;
let audioCtx = null;
const affirmations = [
    "Vous êtes suffisant(e) exactement comme vous êtes 🌱",
    "Chaque respiration est une nouvelle opportunité de paix 🌬️",
    "Vos émotions sont valides et temporaires 🍃",
    "Il est courageux de demander de l'aide quand on en a besoin 🤝",
    "Vous méritez la même gentillesse que vous offrez aux autres 💚",
    "Chaque jour ne doit pas être parfait pour être précieux 🌸",
    "Vos progrès, même petits, comptent énormément 🐾",
    "Il est normal d'avoir des hauts et des bas 🌊",
    "Vous avez survécu à 100% de vos jours difficiles jusqu'à présent 💪",
    "La guérison n'est pas linéaire, et c'est parfait ainsi 🌿",
    "Vous êtes plus fort(e) que vous ne le pensez 🌟",
    "Il est ok de prendre soin de vous avant les autres 🕊️",
    "Votre valeur ne dépend pas de votre productivité 🍀",
    "Les sentiments difficiles ne définissent pas qui vous êtes 🌈",
    "Vous avez le droit de mettre des limites saines 🛡️"
];

// Initialisation au chargement de la page
document.addEventListener('DOMContentLoaded', function() {
    initializeVantaBackground();
    initializeTypedText();
    initializeScrollReveal();
    createFloatingElements();
    initializeChat();
    initializeMoodChart();
    initializeZenGarden();
    
    // Message de bienvenue personnalisé
    setTimeout(() => {
        if (!localStorage.getItem('hasVisited')) {
            showWelcomeMessage();
            localStorage.setItem('hasVisited', 'true');
        }
    }, 3000);
});

// Initialisation du fond Vanta.js
function initializeVantaBackground() {
    if (typeof VANTA !== 'undefined') {
        VANTA.NET({
            el: "#vanta-bg",
            mouseControls: true,
            touchControls: true,
            gyroControls: false,
            minHeight: 200.00,
            minWidth: 200.00,
            scale: 1.00,
            scaleMobile: 1.00,
            color: 0x9ca986,
            backgroundColor: 0xf5f3f0,
            points: 8.00,
            maxDistance: 20.00,
            spacing: 16.00
        });
    }
}

// Initialisation du texte animé
function initializeTypedText() {
    if (typeof Typed !== 'undefined') {
        new Typed('#typed-title', {
            strings: [
                'Douce Écoute',
                'Votre espace bien-être',
                'Un chemin vers la paix',
                'Ensemble vers le mieux-être'
            ],
            typeSpeed: 80,
            backSpeed: 50,
            backDelay: 3000,
            loop: true,
            showCursor: true,
            cursorChar: '🌿'
        });
    }
}

// Effet de révélation au scroll
function initializeScrollReveal() {
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('revealed');
                
                // Animation supplémentaire pour les cartes
                if (entry.target.classList.contains('wellness-card')) {
                    anime({
                        targets: entry.target,
                        scale: [0.9, 1],
                        opacity: [0, 1],
                        duration: 600,
                        easing: 'easeOutQuart',
                        delay: Math.random() * 200
                    });
                }
            }
        });
    }, observerOptions);

    document.querySelectorAll('.scroll-reveal, .wellness-card').forEach(el => {
        observer.observe(el);
    });
}

// Création d'éléments flottants naturels
function createFloatingElements() {
    const container = document.getElementById('floating-elements');
    if (!container) return;

    const elements = ['🍃', '🌿', '🌱', '💚', '🕊️'];
    
    for (let i = 0; i < 15; i++) {
        setTimeout(() => {
            createFloatingElement(container, elements[Math.floor(Math.random() * elements.length)]);
        }, i * 400);
    }

    setInterval(() => {
        createFloatingElement(container, elements[Math.floor(Math.random() * elements.length)]);
    }, 3000);
}

function createFloatingElement(container, element) {
    const floater = document.createElement('div');
    floater.className = 'floating-leaf';
    floater.textContent = element;
    floater.style.left = Math.random() * window.innerWidth + 'px';
    floater.style.top = window.innerHeight + 'px';
    floater.style.animationDelay = Math.random() * 2 + 's';
    container.appendChild(floater);

    // Animation de déplacement
    anime({
        targets: floater,
        translateY: -window.innerHeight - 100,
        translateX: (Math.random() - 0.5) * 200,
        rotate: Math.random() * 360,
        duration: 8000 + Math.random() * 4000,
        easing: 'linear',
        complete: () => {
            if (floater.parentNode) {
                floater.parentNode.removeChild(floater);
            }
        }
    });
}

// Navigation fluide
function scrollToSection(sectionId) {
    const element = document.getElementById(sectionId);
    if (element) {
        element.scrollIntoView({ 
            behavior: 'smooth',
            block: 'start'
        });
    }
}

// Message de bienvenue
function showWelcomeMessage() {
    const welcomeModal = document.createElement('div');
    welcomeModal.className = 'fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4';
    welcomeModal.innerHTML = `
        <div class="bg-white/95 backdrop-blur-lg rounded-3xl p-8 max-w-2xl w-full text-center">
            <div class="text-6xl mb-6">🌿</div>
            <h2 class="text-3xl font-bold playfair gradient-text mb-6">Bienvenue dans votre espace bien-être</h2>
            <p class="text-gray-600 mb-8 leading-relaxed">
                Cet espace est conçu pour vous accompagner dans vos moments de détente et de réflexion. 
                Prenez votre temps, explorez les outils disponibles, et souvenez-vous : 
                <strong>chaque pas vers le bien-être compte</strong>.
            </p>
            <div class="flex justify-center space-x-4">
                <button onclick="closeWelcomeMessage()" class="px-8 py-4 bg-gradient-to-r from-sage-green to-soft-blue rounded-full text-white font-semibold hover:shadow-lg transition-all">
                    Commencer l'expérience
                </button>
            </div>
        </div>
    `;
    
    document.body.appendChild(welcomeModal);
    
    anime({
        targets: welcomeModal.querySelector('div'),
        scale: [0.8, 1],
        opacity: [0, 1],
        duration: 500,
        easing: 'easeOutBack'
    });
}

function closeWelcomeMessage() {
    const modal = document.querySelector('.fixed.inset-0');
    if (modal) {
        anime({
            targets: modal.querySelector('div'),
            scale: [1, 0.8],
            opacity: [1, 0],
            duration: 300,
            easing: 'easeInBack',
            complete: () => {
                document.body.removeChild(modal);
            }
        });
    }
}

// Gestion de l'humeur
function selectMood(mood) {
    currentMood = mood;
    const moodMessages = {
        heureux: "Quelle belle énergie ! 🌟 Profitez pleinement de ce moment positif.",
        calme: "La sérénité est un trésor 🕊️ Respirez profondément ce calme intérieur.",
        triste: "C'est ok de ressentir de la tristesse 💚 Je suis là pour vous accompagner.",
        anxieux: "L'anxiété peut être accablante 🌱 Essayons de respirer ensemble.",
        neutre: "Un état neutre est parfait 🍃 C'est l'équilibre qui nous maintient."
    };
    
    document.getElementById('mood-message').textContent = moodMessages[mood];
    
    // Sauvegarder l'humeur
    const moodEntry = {
        mood: mood,
        timestamp: new Date().toISOString(),
        date: new Date().toDateString()
    };
    
    moodHistory.push(moodEntry);
    localStorage.setItem('moodHistory', JSON.stringify(moodHistory));
    
    // Animation sur les boutons
    document.querySelectorAll('.mood-selector').forEach(btn => {
        btn.classList.remove('selected');
    });
    
    event.target.closest('.mood-selector').classList.add('selected');
    
    // Ajouter à la conversation avec délai
    setTimeout(() => {
        addMessage(`Je me sens ${mood}`, 'user');
        setTimeout(() => {
            addMessage(moodMessages[mood], 'bot');
        }, 1200);
    }, 800);
    
    // Mettre à jour le graphique
    updateMoodChart();
}

// Initialisation du chat
function initializeChat() {
    const savedMessages = localStorage.getItem('chatMessages');
    if (savedMessages) {
        chatMessages = JSON.parse(savedMessages);
        chatMessages.forEach(msg => {
            displayMessage(msg.content, msg.sender);
        });
    }
}

// Gestion de l'envoi de messages
function handleKeyPress(event) {
    if (event.key === 'Enter') {
        sendMessage();
    }
}

function sendMessage() {
    const input = document.getElementById('chat-input');
    const message = input.value.trim();
    if (!message) return;

    addMessage(message, 'user');
    input.value = '';
    showTypingIndicator();

    fetch('http://localhost:5001/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: message })
    })
    .then(res => res.json())
    .then(data => {
        hideTypingIndicator();
        addMessage(data.reply, 'bot');
    })
    .catch(err => {
        hideTypingIndicator();
        addMessage("Je n’ai pas pu répondre. Si tu es en détresse, appelle le **3114**.", "bot");
    });
}

function addMessage(content, sender) {
    chatMessages.push({ content, sender, timestamp: new Date() });
    localStorage.setItem('chatMessages', JSON.stringify(chatMessages));
    displayMessage(content, sender);
}

function displayMessage(content, sender) {
    const messagesContainer = document.getElementById('chat-messages');
    const messageDiv = document.createElement('div');
    
    if (sender === 'user') {
        messageDiv.className = 'flex justify-end mb-4';
        messageDiv.innerHTML = `
            <div class="chat-bubble bg-gradient-to-r from-sage-green/30 to-sage-green/40 rounded-2xl px-6 py-4 max-w-xs lg:max-w-md">
                <p class="text-gray-800 leading-relaxed">${content}</p>
                <div class="text-xs text-gray-500 mt-2 text-right">${new Date().toLocaleTimeString('fr-FR', {hour: '2-digit', minute: '2-digit'})}</div>
            </div>
        `;
    } else {
        messageDiv.className = 'flex justify-start mb-4';
        messageDiv.innerHTML = `
            <div class="chat-bubble bg-gradient-to-r from-soft-blue/30 to-soft-blue/40 rounded-2xl px-6 py-4 max-w-xs lg:max-w-md">
                <div class="flex items-start space-x-2">
                    <span class="text-lg">🌿</span>
                    <div>
                        <p class="text-gray-800 leading-relaxed">${content}</p>
                        <div class="text-xs text-gray-500 mt-2">${new Date().toLocaleTimeString('fr-FR', {hour: '2-digit', minute: '2-digit'})}</div>
                    </div>
                </div>
            </div>
        `;
    }
    
    messagesContainer.appendChild(messageDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    
    // Animation d'apparition
    anime({
        targets: messageDiv,
        opacity: [0, 1],
        translateY: [30, 0],
        duration: 600,
        easing: 'easeOutQuart'
    });
}

function showTypingIndicator() {
    document.getElementById('typing-indicator').classList.remove('hidden');
    const container = document.getElementById('chat-messages');
    container.scrollTop = container.scrollHeight;
}

function hideTypingIndicator() {
    document.getElementById('typing-indicator').classList.add('hidden');
}

function generateBotResponse(message) {
    const responses = {
        crisis: [
            "🔴 **Contactez immédiatement le 3114. Votre vie est précieuse. 💚**",
            "Je suis profondément concerné(e). Le 3114 est là pour vous aider 24h/24.",
            "Votre sécurité est la priorité. Appelez le 3114 maintenant."
        ],
        sad: [
            "Je comprends que vous ressentiez de la tristesse. C'est une émotion tout à fait valide 💚",
            "La tristesse est comme les nuages - elle finit toujours par s'éclaircir 🌤️",
            "Respirez doucement. Chaque expiration libère un peu de cette lourdeur 🌬️"
        ],
        anxious: [
            "L'anxiété peut être écrasante. Vous êtes en sécurité ici 🛡️",
            "Concentrons-nous sur votre respiration. Inspirez l'air frais... expirez le stress 🌱",
            "Vos pensées anxieuses ne définissent pas qui vous êtes profondément ✨"
        ],
        happy: [
            "Votre joie est rayonnante ! Continuez à cultiver cette belle énergie 🌟",
            "C'est merveilleux de vous sentir bien ! Profitez pleinement de cet instant 😊",
            "Votre bonheur est mérité. Vous apportez de la lumière autour de vous 💫"
        ],
        default: [
            "Je vous écoute avec attention et compassion. Partagez ce qui est dans votre cœur 💚",
            "Chaque émotion que vous ressentez est valide. Je suis là pour vous accompagner 🤗",
            "Merci de partager avec moi. C'est courageux d'exprimer ses sentiments 🌿",
            "Votre voix compte. Vos mots ont de la valeur 🌸",
            "Je suis présent(e) pour vous. Dites-moi ce qui vous préoccupe 🍃"
        ]
    };
    
    // Détection de mots-clés pour les réponses appropriées
    const lowerMessage = message.toLowerCase();
    
    if (lowerMessage.includes('suicide') || lowerMessage.includes('mourir') || lowerMessage.includes('3114') || lowerMessage.includes('me tuer')) {
        return responses.crisis[Math.floor(Math.random() * responses.crisis.length)];
    } else if (lowerMessage.includes('triste') || lowerMessage.includes('mal') || lowerMessage.includes('pleurer') || lowerMessage.includes('déprimé')) {
        return responses.sad[Math.floor(Math.random() * responses.sad.length)];
    } else if (lowerMessage.includes('anxieux') || lowerMessage.includes('stress') || lowerMessage.includes('peur') || lowerMessage.includes('panique')) {
        return responses.anxious[Math.floor(Math.random() * responses.anxious.length)];
    } else if (lowerMessage.includes('heureux') || lowerMessage.includes('bien') || lowerMessage.includes('content') || lowerMessage.includes('joyeux')) {
        return responses.happy[Math.floor(Math.random() * responses.happy.length)];
    } else {
        return responses.default[Math.floor(Math.random() * responses.default.length)];
    }
}

// Exercice de respiration
function startBreathing() {
    if (breathingActive) return;
    
    breathingActive = true;
    const steps = [
        { text: 'Inspirez lentement par le nez', duration: 4000, scale: 1.2 },
        { text: 'Retenez votre souffle', duration: 4000, scale: 1.2 },
        { text: 'Expirez doucement par la bouche', duration: 6000, scale: 1 }
    ];
    
    let currentStep = 0;
    let cycleCount = 0;
    const maxCycles = 5;
    
    function breathingCycle() {
        if (!breathingActive || cycleCount >= maxCycles) {
            endBreathingExercise();
            return;
        }
        
        const step = steps[currentStep];
        
        // Créer l'instruction
        const instruction = document.createElement('div');
        instruction.className = 'fixed top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 bg-white/95 backdrop-blur-lg rounded-3xl p-8 text-center z-50 max-w-md';
        instruction.innerHTML = `
            <h3 class="text-2xl font-bold playfair gradient-text mb-6">${step.text}</h3>
            <div class="breathing-circle mx-auto mb-6"></div>
            <div class="text-sm text-gray-500">Cycle ${cycleCount + 1} sur ${maxCycles}</div>
        `;
        document.body.appendChild(instruction);
        
        // Animation de la bulle
        anime({
            targets: instruction.querySelector('.breathing-circle'),
            scale: [1, step.scale],
            duration: step.duration,
            easing: 'easeInOutSine',
            complete: () => {
                setTimeout(() => {
                    document.body.removeChild(instruction);
                    currentStep = (currentStep + 1) % steps.length;
                    if (currentStep === 0) cycleCount++;
                    
                    setTimeout(breathingCycle, 500);
                }, 500);
            }
        });
    }
    
    breathingCycle();
}

function endBreathingExercise() {
    breathingActive = false;
    
    const completionModal = document.createElement('div');
    completionModal.className = 'fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4';
    completionModal.innerHTML = `
        <div class="bg-white/95 backdrop-blur-lg rounded-3xl p-8 text-center max-w-md">
            <div class="text-6xl mb-6">🌟</div>
            <h3 class="text-2xl font-bold playfair gradient-text mb-4">Exercice terminé !</h3>
            <p class="text-gray-600 mb-6">Comment vous sentez-vous après cette séance de respiration ?</p>
            <button onclick="document.body.removeChild(this.closest('.fixed.inset-0'))" class="px-6 py-3 bg-gradient-to-r from-sage-green to-soft-blue rounded-full text-white font-semibold">
                Continuer
            </button>
        </div>
    `;
    
    document.body.appendChild(completionModal);
}

// Affirmations
function showAffirmation() {
    const affirmationText = document.getElementById('affirmation-text');
    const randomAffirmation = affirmations[Math.floor(Math.random() * affirmations.length)];
    
    anime({
        targets: affirmationText,
        opacity: [1, 0],
        translateY: [0, -10],
        duration: 300,
        complete: () => {
            affirmationText.textContent = randomAffirmation;
            anime({
                targets: affirmationText,
                opacity: [0, 1],
                translateY: [10, 0],
                duration: 300
            });
        }
    });
}



function startSoundSpheres() {
    if (!spheresActive) {
        audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        spheresActive = true;
        generateFloatingSpheres();
    }
}

function generateFloatingSpheres() {
    const area = document.getElementById('sound-sphere-area');
    area.querySelector('p')?.remove();

    const palette = ['#8ca986', '#a8c5d6', '#d4c5a9', '#c9a9b8', '#8ab4b0'];
    const sounds = [ // fréquences Hz associées à des “effets” relaxants
        { label: 'détente', freq: 432, color: palette[0] },
        { label: 'coherence', freq: 528, color: palette[1] },
        { label: 'apaisement', freq: 396, color: palette[2] },
        { label: 'équilibre', freq: 417, color: palette[3] },
        { label: 'sérénité', freq: 639, color: palette[4] }
    ];

    for (let i = 0; i < 6; i++) {
        const { label, freq, color } = sounds[i % sounds.length];
        const sp = document.createElement('div');
        sp.className = 'sphere absolute rounded-full cursor-pointer shadow-lg';
        sp.style.width  = '56px';
        sp.style.height = '56px';
        sp.style.background = `radial-gradient(circle at 30% 30%, ${color}, ${color}88)`;
        sp.style.left = `${10 + Math.random() * 70}%`;
        sp.style.top  = `${10 + Math.random() * 70}%`;
        sp.dataset.freq = freq;
        sp.dataset.label = label;
        area.appendChild(sp);

        // dérive lente aléatoire
        randomDrift(sp);

        // clic = son + micro-animation
        sp.addEventListener('click', () => playRelaxSound(sp));
    }
}

function randomDrift(el) {
    const dur = 4000 + Math.random() * 3000;
    anime({
        targets: el,
        translateX: (Math.random() - 0.5) * 60,
        translateY: (Math.random() - 0.5) * 60,
        duration: dur,
        easing: 'easeInOutSine',
        complete: () => randomDrift(el)
    });
}

function playRelaxSound(sphere) {
    const freq = parseFloat(sphere.dataset.freq);
    const label = sphere.dataset.label;

    // Oscillateur + enveloppe douce
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = 'sine';
    osc.frequency.value = freq;
    osc.connect(gain);
    gain.connect(audioCtx.destination);

    gain.gain.setValueAtTime(0, audioCtx.currentTime);
    gain.gain.linearRampToValueAtTime(0.25, audioCtx.currentTime + 0.3);
    gain.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + 2.5);

    osc.start();
    osc.stop(audioCtx.currentTime + 2.5);

    // feedback visuel
    anime({
        targets: sphere,
        scale: [1, 1.3, 1],
        boxShadow: [`0 0 0 ${sphere.style.background}, 0 0 20px ${sphere.style.background}ff`, `0 0 0 20px transparent`, `0 0 0 0 transparent`],
        duration: 800,
        easing: 'easeOutQuart'
    });

    // petit texte éphémère
    showFloatingWord(sphere, label);
}

function showFloatingWord(sphere, word) {
    const txt = document.createElement('span');
    txt.className = 'absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 text-white text-xs font-medium pointer-events-none';
    txt.textContent = word;
    sphere.appendChild(txt);
    anime({
        targets: txt,
        translateY: -40,
        opacity: [1, 0],
        scale: [0.8, 1.2],
        duration: 1200,
        easing: 'easeOutQuart',
        complete: () => txt.remove()
    });
}

// Arrêt & remerciement
function stopSoundSpheres() {
    spheresActive = false;
    document.querySelectorAll('.sphere').forEach(s => s.remove());
    showSoundCloseModal();
}

// Bouton optionnel pour quitter
function addExitButton() {
    const area = document.getElementById('sound-sphere-area');
    const btn = document.createElement('button');
    btn.className = 'absolute bottom-3 right-3 px-3 py-1 bg-white/20 text-white text-xs rounded-full backdrop-blur';
    btn.textContent = 'Terminer';
    btn.onclick = stopSoundSpheres;
    area.appendChild(btn);
}

function showSoundCloseModal() {
    const modal = document.createElement('div');
    modal.className = 'fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4';
    modal.innerHTML = `
        <div class="bg-white/95 backdrop-blur-lg rounded-3xl p-8 text-center max-w-md">
            <div class="text-5xl mb-4">🎶</div>
            <h3 class="text-2xl font-bold playfair gradient-text mb-4">Espace sonore terminé</h3>
            <p class="text-gray-600 mb-6">
                Vos vibrations vous accompagnent encore quelques instants. Respirez-les pleinement.
            </p>
            <button onclick="document.body.removeChild(this.closest('.fixed.inset-0'))"
                class="px-6 py-3 bg-gradient-to-r from-indigo-400 to-violet-500 rounded-full text-white font-semibold">
                Merci
            </button>
        </div>
    `;
    document.body.appendChild(modal);
}

// on ajoute le bouton « Terminer » après 3 s
setTimeout(() => { if (spheresActive) addExitButton(); }, 3000);
function playAmbient(type) {
    const forestSound = document.getElementById('forest-sound');
    const oceanSound = document.getElementById('ocean-sound');
    const rainSound = document.getElementById('rain-sound');

    // Référence au son choisi
    let selectedSound;
    if (type === 'forest') selectedSound = forestSound;
    else if (type === 'ocean') selectedSound = oceanSound;
    else if (type === 'rain') selectedSound = rainSound;

    // Si le son est déjà en train de jouer, on l'arrête
    if (!selectedSound) return;
    if (!selectedSound.paused) {
        selectedSound.pause();
        selectedSound.currentTime = 0;
        return;
    }

    // Arrêter tous les autres sons
    [forestSound, oceanSound, rainSound].forEach(sound => {
        if (sound !== selectedSound) {
            sound.pause();
            sound.currentTime = 0;
        }
    });

    // Jouer le son sélectionné
    selectedSound.play().catch(e => {
        console.error("🔇 Erreur lecture :", e);
        alert("Le son n’a pas pu être joué.");
    });
}


function showAmbientMessage(message) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'fixed top-20 right-4 bg-gradient-to-r from-sage-green to-soft-blue text-white px-6 py-3 rounded-full z-50';
    messageDiv.textContent = message;
    document.body.appendChild(messageDiv);
    
    anime({
        targets: messageDiv,
        translateX: [100, 0],
        opacity: [0, 1],
        duration: 300,
        easing: 'easeOutQuart',
        complete: () => {
            setTimeout(() => {
                anime({
                    targets: messageDiv,
                    translateX: [0, 100],
                    opacity: [1, 0],
                    duration: 300,
                    easing: 'easeInQuart',
                    complete: () => {
                        document.body.removeChild(messageDiv);
                    }
                });
            }, 2000);
        }
    });
}

// Journal intime
function openJournal() {
    const modal = document.createElement('div');
    modal.className = 'fixed inset-0 bg-black/40 backdrop-blur-sm z-50 flex items-center justify-center p-4';
    modal.innerHTML = `
        <div class="bg-white/95 backdrop-blur-lg rounded-3xl p-8 max-w-3xl w-full max-h-[90vh] overflow-y-auto">
            <h3 class="text-3xl font-bold playfair gradient-text mb-6">📔 Carnet Intime</h3>
            <p class="text-gray-600 mb-6 leading-relaxed">
                Cet espace est totalement privé. Écrivez librement vos pensées, émotions, ou ce qui vous préoccupe.
            </p>
            <textarea 
                id="journal-text" 
                placeholder="Qu'est-ce qui se passe dans votre cœur et votre esprit aujourd'hui..."
                class="w-full h-64 p-6 border border-gray-200 rounded-2xl resize-none focus:outline-none focus:ring-2 focus:ring-sage-green/50 leading-relaxed"
            ></textarea>
            <div class="flex justify-end space-x-4 mt-6">
                <button onclick="closeJournal()" class="px-6 py-3 bg-gray-300 rounded-full text-gray-700 hover:bg-gray-400 transition-all">
                    Fermer
                </button>
                <button onclick="saveJournal()" class="cta-button px-6 py-3 rounded-full text-white font-semibold hover:shadow-lg transition-all">
                    Sauvegarder
                </button>
            </div>
        </div>
    `;
    
    document.body.appendChild(modal);
    
    // Animation d'apparition
    anime({
        targets: modal.querySelector('div'),
        scale: [0.8, 1],
        opacity: [0, 1],
        duration: 400,
        easing: 'easeOutBack'
    });
    
    // Charger le contenu sauvegardé
    const savedJournal = localStorage.getItem('journalContent');
    if (savedJournal) {
        document.getElementById('journal-text').value = savedJournal;
    }
}

function closeJournal() {
    const modal = document.querySelector('.fixed.inset-0');
    if (modal) {
        anime({
            targets: modal.querySelector('div'),
            scale: [1, 0.8],
            opacity: [1, 0],
            duration: 200,
            easing: 'easeInBack',
            complete: () => {
                document.body.removeChild(modal);
            }
        });
    }
}

function saveJournal() {
    const content = document.getElementById('journal-text').value;
    localStorage.setItem('journalContent', content);
    
    // Message de confirmation
    const button = document.querySelector('.cta-button');
    const originalText = button.textContent;
    button.textContent = '✅ Sauvegardé';
    button.style.background = 'linear-gradient(135deg, #10b981, #059669)';
    
    setTimeout(() => {
        button.textContent = originalText;
        button.style.background = '';
        closeJournal();
    }, 1500);
}

// Graphique d'humeur
// Graphique d'humeur amélioré
function initializeMoodChart() {
  const chartContainer = document.getElementById('mood-chart');
  if (!chartContainer || typeof echarts === 'undefined') return;
  updateMoodChart();
}

function updateMoodChart() {
  const chartContainer = document.getElementById('mood-chart');
  if (!chartContainer || typeof echarts === 'undefined') return;

  const chart = echarts.getInstanceByDom(chartContainer) || echarts.init(chartContainer);

  // Valeurs numériques pour chaque humeur
  const moodValues = { heureux: 5, calme: 4, neutre: 3, triste: 2, anxieux: 1 };
  const moodLabels = {
    heureux: "Heureux(se)",
    calme: "Calme",
    neutre: "Neutre",
    triste: "Triste",
    anxieux: "Anxieux(se)"
  };

  // Générer les 7 derniers jours
  const last7Days = [];
  const rawData = [];

  for (let i = 6; i >= 0; i--) {
    const date = new Date();
    date.setDate(date.getDate() - i);
    const dateStr = date.toDateString();
    const dayLabel = date.toLocaleDateString('fr-FR', { weekday: 'short' });

    const dayMoods = moodHistory.filter(entry => entry.date === dateStr);

    if (dayMoods.length > 0) {
      const moodsList = dayMoods.map(e => e.mood);
      const avg = moodsList.reduce((sum, mood) => sum + moodValues[mood], 0) / moodsList.length;
      last7Days.push(dayLabel);
      rawData.push({
        value: avg,
        moods: moodsList,
        date: date.toLocaleDateString('fr-FR', { weekday: 'long' })
      });
    } else {
      last7Days.push(dayLabel);
      rawData.push(null);
    }
  }

  // Couleurs selon l’humeur dominante
  const getColor = (avg) => {
    if (avg >= 4.5) return '#8ca683';    // vert doux → heureux
    if (avg >= 3.5) return '#a8c5d6';    // bleu doux → calme
    if (avg >= 2.5) return '#d4c5a9';    // beige → neutre
    if (avg >= 1.5) return '#d6a8a8';    // rose doux → triste
    return '#c9a9b8';                    // lavande → anxieux
  };

  const seriesData = rawData.map(item => 
    item ? { value: Math.round(item.value * 10) / 10 } : '-'
  );

  const option = {
    tooltip: {
      trigger: 'axis',
      formatter: (params) => {
        const param = params[0];
        if (param.value === '-') return `${last7Days[param.dataIndex]}<br/>Aucune donnée`;
        
        const dayData = rawData[param.dataIndex];
        const moodList = [...new Set(dayData.moods)].map(m => moodLabels[m]).join(', ');
        return `${dayData.date}<br/>Humeur(s) : ${moodList}<br/>Moyenne : ${param.value}/5`;
      },
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#9ca986',
      borderRadius: 12,
      padding: 12,
      textStyle: { color: '#4a4a4a', fontSize: 14 }
    },
    grid: {
      left: '5%',
      right: '5%',
      top: '10%',
      bottom: '15%'
    },
    xAxis: {
      type: 'category',
      data: last7Days,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: {
        color: '#666',
        fontSize: 12,
        fontWeight: '500'
      }
    },
    yAxis: {
      type: 'value',
      min: 1,
      max: 5,
      splitLine: { show: false },
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { show: false }
    },
    series: [{
      data: seriesData,
      type: 'line',
      smooth: true,
      symbol: 'circle',
      symbolSize: 10,
      lineStyle: {
        width: 3,
        color: '#9ca986'
      },
      itemStyle: {
        color: function(params) {
          return params.value !== '-' ? getColor(params.value) : '#ccc';
        },
        borderColor: '#fff',
        borderWidth: 2
      },
      emphasis: {
        itemStyle: {
          shadowBlur: 10,
          shadowColor: 'rgba(156, 169, 134, 0.5)'
        }
      }
    }]
  };

  chart.setOption(option, true);
}
// Affichage des ressources
function showResources() {
    scrollToSection('resources');
    
    // Animation d'appel à l'action
    anime({
        targets: '#resources .wellness-card',
        scale: [1, 1.02, 1],
        duration: 1000,
        easing: 'easeInOutSine'
    });
}

// Gestion du défilement fluide
window.addEventListener('scroll', () => {
    const nav = document.querySelector('nav');
    if (window.scrollY > 100) {
        nav.classList.add('bg-white/40');
    } else {
        nav.classList.remove('bg-white/40');
    }
});

// Nettoyage à la fermeture
window.addEventListener('beforeunload', () => {
    localStorage.setItem('lastVisit', new Date().toISOString());
});

// Fonction pour effacer toutes les données (pour la confidentialité)
function clearAllData() {
    if (confirm('Êtes-vous sûr(e) de vouloir effacer toutes vos données ? Cette action est irréversible.')) {
        localStorage.removeItem('chatMessages');
        localStorage.removeItem('journalContent');
        localStorage.removeItem('moodHistory');
        localStorage.removeItem('hasVisited');
        
        alert('🗑️ Toutes vos données ont été effacées. La page va se recharger.');
        window.location.reload();
    }
}

// 🔥 Mode plein écran du chat
let isChatFullscreen = false;

function toggleChatFullscreen() {
    const chatSection = document.getElementById('chat');
    const toggleBtn = document.getElementById('fullscreen-toggle');

    if (isChatFullscreen) {
        chatSection.classList.remove('chat-fullscreen');
        toggleBtn.innerHTML = '📱 Plein écran';
        isChatFullscreen = false;
    } else {
        chatSection.classList.add('chat-fullscreen');
        toggleBtn.innerHTML = '↩️ Quitter plein écran';
        isChatFullscreen = true;
    }

    // Scroll vers le bas
    const messages = document.getElementById('chat-messages');
    messages.scrollTop = messages.scrollHeight;
}

// Initialisation au chargement de la page (complète)
document.addEventListener('DOMContentLoaded', function() {
    initializeVantaBackground();
    initializeTypedText();
    initializeScrollReveal();
    createFloatingElements();
    initializeChat();
    initializeMoodChart();
    initializeZenGarden();
    
    // Message de bienvenue
    setTimeout(() => {
        if (!localStorage.getItem('hasVisited')) {
            showWelcomeMessage();
            localStorage.setItem('hasVisited', 'true');
        }
    }, 3000);

    // 🔥 Attacher le bouton plein écran
    const toggleBtn = document.getElementById('fullscreen-toggle');
    if (toggleBtn) {
        toggleBtn.addEventListener('click', toggleChatFullscreen);
    }

    // 🔒 Bouton "Effacer mes données"
    const privacyButton = document.createElement('button');
    privacyButton.textContent = '🗑️ Effacer mes données';
    privacyButton.className = 'fixed bottom-4 right-4 px-4 py-2 bg-gray-500 text-white rounded-full text-sm opacity-50 hover:opacity-100 transition-all z-40';
    privacyButton.onclick = clearAllData;
    document.body.appendChild(privacyButton);
});