import { BottomTabScreenProps } from '@react-navigation/bottom-tabs';
import { CompositeScreenProps, NavigatorScreenParams } from '@react-navigation/native';
import { NativeStackScreenProps } from '@react-navigation/native-stack';

import { AuthSession, OtpPurpose } from '../types/auth';
import { Species } from '../types/app';

export type AuthStackParamList = {
  Welcome: undefined;
  SignIn: undefined;
  SignUp: undefined;
  OTPVerification: { email: string; purpose: OtpPurpose };
  ForgotPassword: undefined;
  VerificationSuccess: {
    purpose: OtpPurpose;
    session?: AuthSession;
    resetToken?: string;
  };
  ResetPassword: { resetToken: string };
};

export type AuthScreenProps<T extends keyof AuthStackParamList> =
  NativeStackScreenProps<AuthStackParamList, T>;

export type HomeStackParamList = {
  HomeMain: undefined;
  ChangeFocus: undefined;
  Map: undefined;
  Challenges: undefined;
  Event: undefined;
  CommunityFeed: undefined;
  CreatePost: undefined;
  EditPost: { postId: string };
  Notifications: undefined;
  Chatbot: undefined;
  ScanHistory: undefined;
  SubmitSpecies: undefined;
};

export type ExploreStackParamList = {
  ExploreMain: undefined;
  SpeciesDetail: { speciesId: string; species?: Species } | undefined;
  Filter: undefined;
};

export type ScanStackParamList = {
  Camera: undefined;
  UploadPhoto: undefined;
  AILoading: { picked?: boolean } | undefined;
  IdentificationResult: undefined;
  SaveObservation: { fromJournal?: boolean; entryId?: string } | undefined;
  ObservationSaved: { journal: boolean; eventBonusXp?: number; eventTitle?: string } | undefined;
  ScanHistory: undefined;
};

export type JournalStackParamList = {
  JournalMain: undefined;
  JournalDetail: { entryId: string } | undefined;
  Map: undefined;
};

export type ProfileStackParamList = {
  ProfileMain: undefined;
  Settings: undefined;
  EditProfile: undefined;
  SavedItems: undefined;
  NewTicket: { categoryKey: string } | undefined;
  TicketSent: { category: string; submittedAt: string };
  DeleteAccount: undefined;
  SubmitSpecies: undefined;
  MySubmissions: undefined;
  Leaderboard: undefined;
  Notifications: undefined;
  ScanHistory: undefined;
  CommunityFeed: undefined;
  CreatePost: undefined;
  EditPost: { postId: string };
  Event: undefined;
  Challenges: undefined;
  Map: undefined;
};

export type TabParamList = {
  Home: NavigatorScreenParams<HomeStackParamList>;
  Explore: NavigatorScreenParams<ExploreStackParamList>;
  Scan: NavigatorScreenParams<ScanStackParamList>;
  Journal: NavigatorScreenParams<JournalStackParamList>;
  Profile: NavigatorScreenParams<ProfileStackParamList>;
};

export type RootStackParamList = {
  Permissions: undefined;
  CitizenShell: NavigatorScreenParams<TabParamList>;
};

export type RootStackScreenProps<T extends keyof RootStackParamList> =
  NativeStackScreenProps<RootStackParamList, T>;

type TabScreenProps<T extends keyof TabParamList> = BottomTabScreenProps<
  TabParamList,
  T
>;

export type HomeStackScreenProps<T extends keyof HomeStackParamList> =
  CompositeScreenProps<
    NativeStackScreenProps<HomeStackParamList, T>,
    TabScreenProps<'Home'>
  >;

export type ExploreStackScreenProps<T extends keyof ExploreStackParamList> =
  CompositeScreenProps<
    NativeStackScreenProps<ExploreStackParamList, T>,
    TabScreenProps<'Explore'>
  >;

export type ScanStackScreenProps<T extends keyof ScanStackParamList> =
  CompositeScreenProps<
    NativeStackScreenProps<ScanStackParamList, T>,
    TabScreenProps<'Scan'>
  >;

export type JournalStackScreenProps<T extends keyof JournalStackParamList> =
  CompositeScreenProps<
    NativeStackScreenProps<JournalStackParamList, T>,
    TabScreenProps<'Journal'>
  >;

export type ProfileStackScreenProps<T extends keyof ProfileStackParamList> =
  CompositeScreenProps<
    NativeStackScreenProps<ProfileStackParamList, T>,
    TabScreenProps<'Profile'>
  >;
