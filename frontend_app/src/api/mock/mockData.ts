// Mock data tĩnh
import speciesData from '../../../assets/data/species_data.json';
import classMapData from '../../../assets/models/class_map.json';
import {
  Badge,
  Challenge,
  CitizenProfile,
  CommunityPost,
  EventItem,
  Highlight,
  HelpCategory,
  JournalEntry,
  LeaderboardUser,
  NotificationItem,
  Observation,
  PlantGroup,
  Species,
  Submission,
} from '../../types/app';

export const speciesImages = {
  lotus: require('../../../assets/images/explore/lotus.png'),
  lotusBig: require('../../../assets/images/explore/lotus_big.png'),
  lotusJournal: require('../../../assets/images/explore/lotus_journal.png'),
  sunflower: require('../../../assets/images/explore/sunflower.png'),
  sunflowerBig: require('../../../assets/images/explore/sunflower_big.png'),
  bamboo: require('../../../assets/images/explore/bamboo.png'),
  fern: require('../../../assets/images/explore/fern.png'),
  orchid: require('../../../assets/images/explore/orchid.png'),
  rose: require('../../../assets/images/explore/rose.png'),
  rice: require('../../../assets/images/explore/highlight_rice.png'),
  redleaf: require('../../../assets/images/explore/redleaf.png'),
  blueorchid: require('../../../assets/images/explore/blueorchid.png'),
  unknownfern: require('../../../assets/images/explore/unknownfern.png'),
  unknownplant: require('../../../assets/images/explore/unknownplant.png'),
  communityLotus: require('../../../assets/images/explore/community_lotus.png'),
  eventForest: require('../../../assets/images/explore/event_forest.png'),
  eventBamboo: require('../../../assets/images/explore/event_bamboo.png'),
  homeHero: require('../../../assets/images/explore/home_hero.png'),
  highlightLotus: require('../../../assets/images/explore/highlight_lotus.png'),
  highlightRice: require('../../../assets/images/explore/highlight_rice.png'),
  highlightBamboo: require('../../../assets/images/explore/highlight_bamboo.png'),
  permissionsForest: require('../../../assets/images/explore/permissions_forest.png'),
  avatarEllie: require('../../../assets/images/explore/avatar_ellie.png'),
  mapBg: require('../../../assets/images/explore/map_bg.png'),
  challengeNatural: require('../../../assets/images/explore/challenge_natural.png'),
  challengeAutumn: require('../../../assets/images/explore/challenge_autumn.png'),
  challengeBird: require('../../../assets/images/explore/challenge_bird.png'),
  focusPlants: require('../../../assets/images/explore/focus_plants.png'),
  focusAnimals: require('../../../assets/images/explore/focus_animals.png'),
  cameraPreview: require('../../../assets/images/explore/lotus_big.png'),
};

export const speciesCatalog: Species[] = [
  {
    id: 'lotus',
    common: 'Lotus',
    scientific: 'Nelumbo nucifera',
    group: 'flowers',
    image: speciesImages.lotus,
    overview:
      'A sacred flower in many Asian cultures, known for its beauty and resilience.',
    quickFacts:
      'A sacred flower in many Asian cultures, known for its beauty and resilience.',
    tags: ['Plant', 'Aquatic'],
    colorSwatches: ['#F4A7C3', '#E8C547', '#5B7306', '#7A8F4E'],
    locationText: 'Tao Dan Park, District 1',
  },
  {
    id: 'sunflower',
    common: 'Sunflower',
    scientific: 'Helianthus annuus',
    group: 'flowers',
    image: speciesImages.sunflower,
    overview:
      'A tall annual plant with large yellow flowers, native to North America. It is widely cultivated and attracts many pollinators, including bees and butterflies.',
    tags: ['Plant'],
    colorSwatches: ['#F5C842', '#E8A020', '#6B4F2A', '#7A8F4E'],
    warning:
      'Non-toxic to humans. Avoid eating ornamental plants unless identified as edible.',
    locationText: 'Native to North America. Common in gardens and field.',
  },
  {
    id: 'bamboo',
    common: 'Bamboo',
    scientific: 'Bambusoideae',
    group: 'trees',
    image: speciesImages.bamboo,
    overview:
      'Fast-growing grasses found across Asia, used in construction, crafts and cooking.',
    tags: ['Plant'],
    colorSwatches: ['#9DBF6A', '#5B7306', '#3E5A2A'],
    locationText: 'Common in tropical parks and gardens.',
  },
  {
    id: 'fern',
    common: 'Fern',
    scientific: 'Pteridophyta',
    group: 'herbs',
    image: speciesImages.fern,
    overview:
      'Ancient plants that reproduce via spores, thriving in moist shaded forests.',
    tags: ['Plant'],
    colorSwatches: ['#4F7A3A', '#2E5224', '#8FAE6A'],
    locationText: 'Common in forests and shaded gardens.',
  },
  {
    id: 'orchid',
    common: 'Orchid',
    scientific: 'Orchidaceae',
    group: 'flowers',
    image: speciesImages.orchid,
    overview:
      'One of the largest families of flowering plants, prized for elegant blooms.',
    tags: ['Plant'],
    colorSwatches: ['#C77DBB', '#8E4F86', '#5B7306'],
    locationText: 'Native to tropical Asia. Common as a houseplant.',
  },
  {
    id: 'rice',
    common: 'Rice',
    scientific: 'Oryza sativa',
    group: 'herbs',
    image: speciesImages.rice,
    overview: 'A staple crop feeding more than half of the world population.',
    tags: ['Plant'],
    colorSwatches: ['#C9D66B', '#8FAE4E', '#5B7306'],
    locationText: 'Cultivated across Vietnam river deltas.',
  },
  {
    id: 'rose',
    common: 'Rose',
    scientific: 'Rosa',
    group: 'flowers',
    image: speciesImages.rose,
    overview: 'A classic flowering shrub, symbol of love and beauty.',
    tags: ['Plant'],
    colorSwatches: ['#E56B8A', '#C24E3E', '#5B7306'],
    locationText: 'Common in gardens and urban parks.',
  },
  {
    id: 'redleaf',
    common: 'Red Leaf Plant',
    scientific: 'Iresine herbstii',
    group: 'other',
    image: speciesImages.redleaf,
    overview: 'An ornamental plant grown for its vivid red foliage.',
    tags: ['Plant'],
    colorSwatches: ['#C24E3E', '#8E2F24', '#5B7306'],
    locationText: 'Common in tropical gardens.',
  },
  {
    id: 'blueorchid',
    common: 'Blue Orchid',
    scientific: 'Phalaenopsis',
    group: 'flowers',
    image: speciesImages.blueorchid,
    overview: 'A striking orchid variety with cool-toned blooms.',
    tags: ['Plant'],
    colorSwatches: ['#7A6FC0', '#4F4790', '#5B7306'],
    locationText: 'Cultivated hybrid, common as a houseplant.',
  },
  {
    id: 'unknownfern',
    common: 'Unknown Fern',
    scientific: '—',
    group: 'herbs',
    image: speciesImages.unknownfern,
    overview: 'A fern awaiting expert confirmation.',
    tags: ['Plant'],
    colorSwatches: ['#4F7A3A', '#2E5224'],
    locationText: 'Location pending review.',
  },
  {
    id: 'unknownplant',
    common: 'Unknown Plant',
    scientific: '—',
    group: 'other',
    image: speciesImages.unknownplant,
    overview: 'Identification failed — try another photo for better results.',
    tags: ['Plant'],
    colorSwatches: ['#8FAE6A', '#5B7306'],
    locationText: 'Tao Dan Park, District 1',
  },
];

export const highlights: Highlight[] = [
  { speciesId: 'lotus', tagline: 'Symbol of purity' },
  { speciesId: 'rice', tagline: 'A staple crop' },
  { speciesId: 'bamboo', tagline: 'Fast-growing' },
];

export const seedObservations: Observation[] = [
  {
    id: 'obs-1',
    speciesId: 'lotus',
    date: 'Oct 10, 2026 - 11:36 PM',
    location: 'Tao Dan Park, District 1',
    status: 'success',
    image: speciesImages.lotus,
  },
  {
    id: 'obs-2',
    speciesId: 'fern',
    date: 'Oct 4, 2026 - 10:04 AM',
    location: 'Tao Dan Park, District 1',
    status: 'success',
    image: speciesImages.fern,
  },
  {
    id: 'obs-3',
    speciesId: 'orchid',
    date: 'Sep 27, 2026 - 13:31 PM',
    location: 'Ben Thanh Market Garden',
    status: 'success',
    image: speciesImages.orchid,
  },
  {
    id: 'obs-4',
    speciesId: 'unknownplant',
    date: 'Sep 25, 2026 - 08:22 AM',
    location: 'Tao Dan Park, District 1',
    status: 'fail',
    image: speciesImages.unknownplant,
  },
];

export const seedJournal: JournalEntry[] = [
  {
    id: 'jr-1',
    speciesId: 'lotus',
    date: 'Oct 10, 2026 - 11:36 PM',
    createdAt: '2026-10-10T23:36:00',
    location: 'Tao Dan Park, District 1',
    notes: 'Found near the pond, many flowers in bloom.',
    photos: [
      speciesImages.lotusJournal,
      speciesImages.highlightLotus,
      speciesImages.communityLotus,
      speciesImages.fern,
    ],
  },
  {
    id: 'jr-2',
    speciesId: 'rose',
    date: 'Oct 10, 2026 - 11:50 PM',
    createdAt: '2026-10-10T23:50:00',
    location: 'Tao Dan Park, District 1',
    notes: 'A single bloom near the east gate.',
    photos: [speciesImages.rose],
  },
];

export const leaderboard: LeaderboardUser[] = [
  { id: 'u1', name: 'Jeonghan', initials: 'JH', xp: 1250 },
  { id: 'u2', name: 'Joshua', initials: 'JS', xp: 1150 },
  { id: 'u3', name: 'Wonwoo', initials: 'WW', xp: 1100 },
  { id: 'u4', name: 'Seungcheol', initials: 'SC', xp: 1050 },
  { id: 'u5', name: 'Mingyu', initials: 'MG', xp: 1000 },
  { id: 'u6', name: 'Seokmin', initials: 'SM', xp: 950 },
  { id: 'u7', name: 'Chan Lee', initials: 'CL', xp: 900 },
];

export const communityFeed: CommunityPost[] = [
  {
    id: 'post-1',
    author: 'Ellie',
    initials: 'E',
    timeAgo: '1 hour ago',
    text: 'Found a beautiful lotus at Tao Dan Park!',
    image: speciesImages.communityLotus,
    likes: 234,
    comments: 12,
    tag: 'Lotus',
  },
  {
    id: 'post-2',
    author: 'Jeonghan',
    initials: 'J',
    timeAgo: '30 minutes ago',
    text: 'This flower looks like a wild orchid!',
    image: speciesImages.orchid,
    likes: 152,
    comments: 8,
    tag: 'Orchid',
  },
];

export const events: EventItem[] = [
  {
    id: 'ev-1',
    title: 'City Plant Discovery',
    date: 'Oct 19, 2026',
    location: 'Tao Dan Park',
    image: speciesImages.eventForest,
    status: 'upcoming',
  },
  {
    id: 'ev-2',
    title: 'Urban Green Walk',
    date: 'Oct 15, 2026',
    location: 'Tao Dan Park',
    image: speciesImages.eventBamboo,
    status: 'upcoming',
  },
  {
    id: 'ev-3',
    title: 'Urban Birdwatching Day',
    date: 'Oct 8, 2026',
    location: 'Central Park',
    image: speciesImages.eventForest,
    status: 'past',
  },
];

export const challenges: Challenge[] = [
  {
    id: 'ch-1',
    title: 'Natural Challenge',
    subtitle: 'Complete 3 plant species today',
    image: speciesImages.challengeNatural,
    xp: 350,
    progress: 2,
    total: 3,
    period: 'ongoing',
    daysLeft: '2 days more',
  },
  {
    id: 'ch-2',
    title: 'Autumn Plant Challenge',
    subtitle: 'Complete 3 autumn plant species this week',
    image: speciesImages.challengeAutumn,
    xp: 500,
    progress: 1,
    total: 3,
    period: 'ongoing',
    daysLeft: '2 days more',
  },
  {
    id: 'ch-3',
    title: 'Bird Watching Challenges',
    subtitle: 'Complete 3 bird species this week',
    image: speciesImages.challengeBird,
    xp: 400,
    progress: 1,
    total: 3,
    period: 'ongoing',
    daysLeft: '2 days more',
  },
  {
    id: 'ch-4',
    title: 'Winter Bloom Hunt',
    subtitle: 'Discover 2 winter flowers',
    image: speciesImages.challengeAutumn,
    xp: 300,
    progress: 0,
    total: 2,
    period: 'upcoming',
  },
];

export const notifications: NotificationItem[] = [
  {
    id: 'nt-1',
    title: 'Your observation has been verified',
    subtitle: 'Lotus was confirmed by our expert.',
    time: '2h ago',
    kind: 'alert',
    unread: true,
    icon: 'check-circle',
  },
  {
    id: 'nt-2',
    title: 'New event available',
    subtitle: 'Urban Birdwatching Day',
    time: '5h ago',
    kind: 'alert',
    unread: false,
    icon: 'calendar',
  },
  {
    id: 'nt-3',
    title: 'Challenge completed',
    subtitle: 'You earned 200 XP!',
    time: '1d ago',
    kind: 'system',
    unread: false,
    icon: 'award',
  },
  {
    id: 'nt-4',
    title: 'Community reply',
    subtitle: 'Joshua replied to your post.',
    time: '1d ago',
    kind: 'system',
    unread: false,
    icon: 'message-circle',
  },
];

export const seedSubmissions: Submission[] = [
  {
    id: 'sb-1',
    name: 'Red Leaf Plant',
    image: speciesImages.redleaf,
    submittedAt: 'Oct 11, 2026',
    status: 'pending',
  },
  {
    id: 'sb-2',
    name: 'Blue Orchid',
    image: speciesImages.blueorchid,
    submittedAt: 'Oct 4, 2026',
    status: 'approved',
  },
  {
    id: 'sb-3',
    name: 'Unknown Fern',
    image: speciesImages.unknownfern,
    submittedAt: 'Sep 17, 2026',
    status: 'rejected',
  },
];

export const citizenBadges: Badge[] = [
  { id: 'bd-1', name: 'First Scan', icon: 'camera-outline' },
  { id: 'bd-2', name: 'Plant Explorer', icon: 'sprout' },
  { id: 'bd-3', name: 'Natural Lover', icon: 'heart' },
];

export const seedProfile: CitizenProfile = {
  name: 'Citizen Scientist',
  title: 'Plant Explorer',
  email: '',
  location: 'Ho Chi Minh City',
  avatar: speciesImages.avatarEllie,
  level: 1,
  xp: 0,
  xpMax: 150,
  observations: 0,
  speciesCount: 0,
};

export const helpCategories: HelpCategory[] = [
  {
    key: 'observation',
    title: 'Observation & Scanning',
    subtitle: 'Scan, AI recognition, location, photos',
    icon: 'camera-outline',
    subjects: [
      'Wrong species analyzed',
      'Scan stuck on loading',
      'Photo upload failed',
      'Location is wrong',
    ],
  },
  {
    key: 'technical',
    title: 'Technical Issues',
    subtitle: 'App bugs, performance, errors',
    icon: 'bar-chart-2',
    subjects: [
      'App crashes',
      'Slow performance',
      'Error message shown',
      'Login problem',
    ],
  },
  {
    key: 'events',
    title: 'Events & Challenges',
    subtitle: 'Event info, participation, rewards',
    icon: 'calendar',
    subjects: [
      'Cannot join event',
      'Missing reward',
      'Wrong event info',
      'Other',
    ],
  },
  {
    key: 'rewards',
    title: 'Rewards & Badges',
    subtitle: 'Points, badges, achievements',
    icon: 'award',
    subjects: [
      'Missing points',
      'Badge not unlocked',
      'Wrong level shown',
      'Other',
    ],
  },
  {
    key: 'community',
    title: 'Content & Community',
    subtitle: 'Report content, inappropriate behavior',
    icon: 'users',
    subjects: [
      'Report a post',
      'Inappropriate behavior',
      'Spam or fake account',
      'Other',
    ],
  },
  {
    key: 'other',
    title: 'Other',
    subtitle: 'General inquiries or suggestions',
    icon: 'message-square',
    subjects: ['General question', 'Suggestion', 'Partnership', 'Other'],
  },
];

export function getHelpCategory(key: string): HelpCategory {
  return helpCategories.find((c) => c.key === key) ?? helpCategories[0];
}

const DIVERSE_SPECIES_IMAGES = [
  speciesImages.bamboo,
  speciesImages.orchid,
  speciesImages.rose,
  speciesImages.rice,
  speciesImages.redleaf,
  speciesImages.blueorchid,
  speciesImages.fern,
  speciesImages.sunflower,
  speciesImages.lotus,
];

const CLASS_GROUP_MAP: Record<string, PlantGroup> = {};
for (const entry of (classMapData as any).classes ?? []) {
  if (entry?.species_id && entry?.group) {
    CLASS_GROUP_MAP[entry.species_id] = entry.group as PlantGroup;
  }
}

export function classifySpeciesGroup(
  id: string,
  name = '',
  description = '',
): PlantGroup {
  const keyLow = id.trim().toLowerCase();
  if (CLASS_GROUP_MAP[keyLow]) {
    return CLASS_GROUP_MAP[keyLow];
  }
  const foundStatic = speciesCatalog.find((s) => s.id === keyLow);
  if (foundStatic) return foundStatic.group;

  const text = `${keyLow} ${name.toLowerCase()} ${description.toLowerCase()}`;
  if (
    /eucheuma|gracilaria|sargassum|sea_grapes|hornwort|kelp|algae|spirulina|diatom|water_mimosa/.test(
      keyLow,
    )
  ) {
    return 'herbs';
  }
  if (
    /^(bruguiera|sonneratia|avicennia|aegiceras|star_gooseberry|tea_plant|crepe_myrtle|nipa_palm|pandanus)$/.test(
      keyLow,
    )
  ) {
    return 'trees';
  }
  const animalTokens = [
    'animal', 'ant', 'bat', 'bear', 'bee', 'beetle', 'bird', 'boar', 'buffalo', 'bulbul',
    'butterfly', 'carp', 'cat', 'catfish', 'cattle', 'centipede', 'chicken', 'civet',
    'clam', 'cobia', 'cobra', 'cockle', 'cockroach', 'corbicula', 'crab', 'crane',
    'cricket', 'cuttlefish', 'deer', 'dog', 'dolphin', 'douc', 'dove', 'dragonfly',
    'duck', 'dugong', 'eagle', 'earthworm', 'eel', 'egret', 'elephant', 'ferret',
    'firefly', 'fish', 'frog', 'gaur', 'gecko', 'gibbon', 'goat', 'goby', 'grouper',
    'hawk', 'heron', 'hornbill', 'hornet', 'horse', 'jellyfish', 'kingfisher', 'krait',
    'ladybug', 'leopard', 'lizard', 'loach', 'lobster', 'macaque', 'mackerel', 'magpie',
    'millipede', 'monitor', 'monkey', 'mosquito', 'moth', 'mouse', 'mudskipper',
    'muntjac', 'mussel', 'myna', 'octopus', 'oriole', 'otter', 'owl', 'oyster',
    'pangolin', 'pig', 'pigeon', 'pomfret', 'porcupine', 'prawn', 'python', 'rabbit',
    'rat', 'ridgeback', 'robin', 'saola', 'scad', 'scallop', 'scorpion', 'sea_cucumber',
    'sea_urchin', 'seahorse', 'shark', 'sheep', 'shorthair', 'shrew', 'shrimp', 'skink',
    'snail', 'snake', 'sparrow', 'spider', 'squid', 'squirrel', 'starfish', 'stingray',
    'sunbird', 'swallow', 'swiftlet', 'termite', 'tiger', 'tilapia', 'toad', 'tortoise',
    'tuna', 'turtle', 'viper', 'whale', 'white_eye', 'woodpecker', 'babylonia',
  ];
  if (
    animalTokens.some((kw) => new RegExp(`(^|_|\\b)${kw}($|_|\\b)`).test(keyLow)) ||
    /\b(animal|mammal|bird|snake|fish|frog|toad|butterfly|bee|ant|spider|crab|shrimp|prawn|snail|turtle|tortoise|monkey|ape|bat|squirrel|tiger|bear|elephant|deer|crane|eagle|civet|monitor|clam|mussel|squid|octopus|reptile|amphibian|insect|crustacean|mollusk|coral|jellyfish)\b/.test(
      text,
    )
  ) {
    return 'animals';
  }
  const flowerTokens = [
    'blossom', 'flower', 'rose', 'lotus', 'lily', 'orchid', 'hibiscus', 'chrysanthemum',
    'bougainvillea', 'sunflower', 'morning_glory', 'hydrangea', 'water_lily',
    'water_hyacinth', 'blueorchid',
  ];
  if (
    flowerTokens.some((kw) => keyLow.includes(kw)) ||
    (/\b(flower|blossom|bloom|orchid|rose|lily|lotus)\b/.test(name.toLowerCase()) &&
      !/\b(tree|woody)\b/.test(description.toLowerCase()))
  ) {
    return 'flowers';
  }
  const treeTokens = [
    'tree', 'wood', 'mahogany', 'acacia', 'bamboo', 'banyan', 'pine', 'eucalyptus',
    'mangrove', 'palm', 'almond', 'fig', 'ironwood', 'jackfruit', 'mango', 'rubber',
    'aegiceras', 'avicennia', 'barringtonia', 'bruguiera', 'dalbergia', 'flamboyant',
    'sonneratia', 'star_gooseberry', 'crepe_myrtle', 'tea_plant', 'pandanus',
  ];
  if (
    treeTokens.some((kw) => keyLow.includes(kw)) ||
    /\b(tree|woody|mangrove|timber|palm|fruit tree|canopy)\b/.test(text)
  ) {
    return 'trees';
  }
  return 'herbs';
}

export function isAnimalSpecies(keyOrName: string): boolean {
  return classifySpeciesGroup(keyOrName, keyOrName) === 'animals';
}

export function getImageForSpecies(id: string): any {
  const lower = id.toLowerCase();
  const group = classifySpeciesGroup(id);
  if (lower.includes('bird') || lower.includes('chim') || lower.includes('white_eye') || lower.includes('hornbill') || lower.includes('eagle') || lower.includes('owl') || lower.includes('sparrow') || lower.includes('swallow')) {
    return speciesImages.challengeBird;
  }
  if (group === 'animals') {
    return speciesImages.focusAnimals;
  }
  if (lower.includes('bamboo') || lower.includes('tre') || lower.includes('truc')) return speciesImages.bamboo;
  if (lower.includes('blueorchid')) return speciesImages.blueorchid;
  if (lower.includes('orchid') || lower.includes('lan')) return speciesImages.orchid;
  if (lower.includes('rose') || lower.includes('hong')) return speciesImages.rose;
  if (lower.includes('rice') || lower.includes('lua') || lower.includes('grass')) return speciesImages.rice;
  if (lower.includes('redleaf') || lower.includes('red') || lower.includes('la_do')) return speciesImages.redleaf;
  if (lower.includes('sunflower') || lower.includes('huong_duong')) return speciesImages.sunflower;
  if (lower.includes('lotus') || lower.includes('sen') || lower.includes('sung') || lower.includes('water_lily')) return speciesImages.lotus;
  if (lower.includes('fern') || lower.includes('duong_xi')) return speciesImages.fern;
  if (group === 'trees') return speciesImages.eventForest;
  if (group === 'flowers') return speciesImages.rose;
  if (group === 'herbs') return speciesImages.fern;

  let hash = 0;
  for (let i = 0; i < id.length; i++) {
    hash = (hash * 31 + id.charCodeAt(i)) >>> 0;
  }
  return DIVERSE_SPECIES_IMAGES[hash % DIVERSE_SPECIES_IMAGES.length];
}

export function getSpeciesById(id: string): Species {
  const found = speciesCatalog.find((s) => s.id === id);
  if (found) return found;

  const raw = (speciesData as Record<string, any>)[id];
  const group = classifySpeciesGroup(id, raw?.ten_loai || '', raw?.description || '');
  const isAnimal = group === 'animals';
  const image = getImageForSpecies(id);
  if (raw) {
    const rawName = raw.ten_loai || id;
    const parts = rawName.split(' — ');
    const scientific = parts[0] || '';
    return {
      id,
      common: rawName,
      scientific,
      group,
      image,
      overview: raw.description || raw.color || 'No overview available.',
      quickFacts: raw.color || raw.warning,
      tags: isAnimal ? ['Animal', 'Fauna', 'Vietnam'] : [group.charAt(0).toUpperCase() + group.slice(1), 'Flora', 'Vietnam'],
      colorSwatches: isAnimal ? ['#C24E3E', '#8E2F24', '#D4A373'] : ['#5B7306', '#8FAE4E', '#C9D66B'],
      warning: raw.warning,
      locationText: raw.location || 'Vietnam',
    };
  }

  const readableName = id.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
  return {
    id,
    common: readableName,
    scientific: readableName,
    group,
    image,
    overview: `Species ${readableName} recorded in Vietnam ecosystem.`,
    tags: isAnimal ? ['Animal', 'Wildlife', 'Vietnam'] : ['Plant', 'Wildlife', 'Vietnam'],
    colorSwatches: ['#5B7306', '#8FAE4E'],
    locationText: 'Vietnam',
  };
}

export const funFacts: string[] = [
  'A single large tree can produce enough oxygen for two people to breathe for an entire year.',
  'The lotus flower can regulate its own temperature, much like warm-blooded animals.',
  'Bamboo is the fastest-growing plant on Earth — up to 91 cm in a single day.',
  'Mangrove forests store up to four times more carbon than tropical rainforests.',
  'Many orchids depend on a single species of fungus in the soil to germinate.',
  'Vietnam is home to over 10,000 plant species, with more discovered every year.',
  'Ferns predate dinosaurs — they have existed for more than 360 million years.',
];
