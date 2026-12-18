"""Testes do onboarding_scan. Rode de scripts/: python -m pytest tests -q -p no:cacheprovider"""
import json
import os
import subprocess
import sys

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SCRIPTS)

import onboarding_scan  # noqa: E402

BAD_APP = {
    "app/_layout.tsx": """import * as Notifications from 'expo-notifications';
import { registerForPushNotificationsAsync } from '@/lib/push';
export default function RootLayout() {
  useEffect(() => {
    Notifications.requestPermissionsAsync();
    registerForPushNotificationsAsync();
  }, []);
  return <Stack />;
}""",
    "src/lib/push.ts": """import * as Notifications from 'expo-notifications';
export async function registerForPushNotificationsAsync() {
  const { status } = await Notifications.requestPermissionsAsync();
  return status;
}""",
    "app/onboarding.tsx": """export default function Onboarding() {
  const [hasSeenOnboarding, setHasSeenOnboarding] = useState(false);
  return (
    <FlatList
      horizontal
      pagingEnabled
      data={slides}
      onEndReached={() => setHasSeenOnboarding(true)}
    />
  );
}""",
    "src/screens/Orders.tsx": """import Tooltip from 'react-native-walkthrough-tooltip';
export function Orders() {
  const [showFilterTip, setShowFilterTip] = useState(true);
  return (
    <Tooltip isVisible={showFilterTip} onClose={() => setShowFilterTip(false)}>
      <FilterButton />
    </Tooltip>
  );
}""",
}

GOOD_APP = {
    "app/_layout.tsx": """export default function RootLayout() {
  return <Stack />;
}""",
    "src/features/push/EnablePush.tsx": """import * as Notifications from 'expo-notifications';
import { Linking } from 'react-native';
export function EnablePush() {
  const onAllow = async () => {
    const current = await Notifications.getPermissionsAsync();
    if (current.granted) return;
    if (!current.canAskAgain) return Linking.openSettings();
    await Notifications.requestPermissionsAsync();
  };
  return <Button title="Continuar" onPress={onAllow} />;
}""",
    "src/features/scan/Scanner.tsx": """import { useCameraPermissions } from 'expo-camera';
export function Scanner() {
  const [permission, requestPermission] = useCameraPermissions();
  if (!permission?.granted) {
    return <Button title="Permitir câmera" onPress={requestPermission} />;
  }
  return <CameraView />;
}""",
    "src/onboarding/state.ts": """import { storage } from '@/lib/storage';
export const tipSeen = (id: string) => storage.getBoolean(`tip:${id}:seen`);
export const markTipSeen = (id: string) => storage.set(`tip:${id}:seen`, true);""",
    "src/screens/Orders.tsx": """export function Orders() {
  const [showFilterTip, setShowFilterTip] = useState(true);
  return <Tooltip isVisible={showFilterTip}><FilterButton /></Tooltip>;
}""",
    "src/screens/Gallery.tsx": """export function Gallery() {
  return <FlatList horizontal pagingEnabled data={photos} />;
}""",
    "src/hooks/useOnboarding.ts": """export function useOnboarding() {
  const [showOnboarding, setShowOnboarding] = useState(false);
  const status = useOnboardingQuery();
  useEffect(() => setShowOnboarding(!status.data?.done), [status.data]);
  return showOnboarding;
}""",
}


def build(root, files):
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content + "\n", encoding="utf-8")
    return root


def rules_at(hits):
    return {(h["rule"], h["file"], h["line"]) for h in hits}


def run(*args):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, "onboarding_scan.py"), *args],
                          capture_output=True, text=True)


def test_bad_app_hits_every_rule_with_file_and_line(tmp_path):
    _, hits = onboarding_scan.scan(build(tmp_path, BAD_APP))
    found = rules_at(hits)
    assert ("permissao-na-abertura", "app/_layout.tsx", 5) in found
    assert ("permissao-na-abertura", "app/_layout.tsx", 6) in found  # via função própria em outro arquivo
    assert ("pedido-sem-checar", "src/lib/push.ts", 3) in found
    assert ("negado-sem-ajustes", "app/_layout.tsx", 5) in found
    assert ("carrossel-antes-do-valor", "app/onboarding.tsx", 6) in found
    assert ("dica-sem-persistir", "src/screens/Orders.tsx", 5) in found
    assert ("estado-so-em-memoria", "app/onboarding.tsx", 2) in found


def test_good_app_has_no_findings(tmp_path):
    scanned, hits = onboarding_scan.scan(build(tmp_path, GOOD_APP))
    assert scanned == len(GOOD_APP)
    assert hits == [], hits


def test_request_inside_handler_in_root_layout_is_not_at_launch(tmp_path):
    build(tmp_path, {"App.tsx": """export default function App() {
  const onEnable = async () => {
    const { canAskAgain } = await Location.getForegroundPermissionsAsync();
    if (canAskAgain) await Location.requestForegroundPermissionsAsync();
  };
  return <Button onPress={onEnable} />;
}"""})
    _, hits = onboarding_scan.scan(tmp_path)
    assert not [h for h in hits if h["rule"] in ("permissao-na-abertura", "pedido-sem-checar")]


def test_inline_handler_in_root_layout_is_not_at_launch(tmp_path):
    build(tmp_path, {"app/_layout.tsx": """export default function RootLayout() {
  useEffect(() => {
    SplashScreen.hideAsync();
  }, []);
  return (
    <Stack>
      <Button
        title="Ativar"
        onPress={() => Notifications.requestPermissionsAsync()}
      />
    </Stack>
  );
}"""})
    _, hits = onboarding_scan.scan(tmp_path)
    assert not [h for h in hits if h["rule"] == "permissao-na-abertura"], hits


def test_generic_visible_state_with_chart_tooltip_is_not_a_tip(tmp_path):
    build(tmp_path, {"src/screens/Report.tsx": """export function Report() {
  const [showLegend, setShowLegend] = useState(true);
  return <Chart legend={showLegend}><Tooltip /></Chart>;
}"""})
    _, hits = onboarding_scan.scan(tmp_path)
    assert not [h for h in hits if h["rule"] == "dica-sem-persistir"], hits


def test_hook_with_auto_request_in_root_counts_as_launch(tmp_path):
    build(tmp_path, {"app/_layout.tsx": """export default function RootLayout() {
  const [permission] = useCameraPermissions({ request: true });
  return <Stack />;
}"""})
    _, hits = onboarding_scan.scan(tmp_path)
    assert ("permissao-na-abertura", "app/_layout.tsx", 2) in rules_at(hits)


def test_hook_request_without_reading_state_is_flagged(tmp_path):
    build(tmp_path, {"src/Scan.tsx": """export function Scan() {
  const [permission, askCamera] = useCameraPermissions();
  return <Button onPress={() => askCamera()} />;
}"""})
    _, hits = onboarding_scan.scan(tmp_path)
    assert ("pedido-sem-checar", "src/Scan.tsx", 3) in rules_at(hits)


def test_tour_started_on_tap_is_not_auto(tmp_path):
    build(tmp_path, {"src/Home.tsx": """import { useCopilot } from 'react-native-copilot';
export function Home() {
  const { start } = useCopilot();
  const onHelp = () => {
    start();
  };
  return <Button onPress={onHelp} />;
}"""})
    _, hits = onboarding_scan.scan(tmp_path)
    assert not [h for h in hits if h["rule"] == "dica-sem-persistir"]


def test_tour_started_in_effect_without_persistence_is_flagged(tmp_path):
    build(tmp_path, {"src/Home.tsx": """import { useCopilot } from 'react-native-copilot';
export function Home() {
  const { start } = useCopilot();
  useEffect(() => {
    start();
  }, []);
  return <View />;
}"""})
    _, hits = onboarding_scan.scan(tmp_path)
    assert ("dica-sem-persistir", "src/Home.tsx", 1) in rules_at(hits)


def test_comments_tests_and_node_modules_are_ignored(tmp_path):
    build(tmp_path, {
        "app/_layout.tsx": """export default function RootLayout() {
  useEffect(() => {
    // Notifications.requestPermissionsAsync();
  }, []);
  return <Stack />;
}""",
        "node_modules/lib/index.js": "Notifications.requestPermissionsAsync();",
        "app/_layout.test.tsx": "Notifications.requestPermissionsAsync();",
    })
    scanned, hits = onboarding_scan.scan(tmp_path)
    assert scanned == 1 and hits == []


def test_cli_json_and_exit_codes(tmp_path):
    build(tmp_path, BAD_APP)
    result = run(str(tmp_path), "--json")
    assert result.returncode == 1, result.stderr
    data = json.loads(result.stdout)
    assert data["scanned"] == len(BAD_APP)
    assert {"rule", "sev", "desc", "file", "line", "code"} <= set(data["findings"][0])
    text = run(str(tmp_path))
    assert text.returncode == 1 and "app/_layout.tsx:5" in text.stdout and "pistas" in text.stdout


def test_clean_repo_exits_zero(tmp_path):
    build(tmp_path, GOOD_APP)
    result = run(str(tmp_path))
    assert result.returncode == 0, result.stdout
    assert "0 pistas" in result.stdout


def test_zero_files_or_missing_dir_is_an_error(tmp_path):
    (tmp_path / "README.md").write_text("nada\n")
    result = run(str(tmp_path))
    assert result.returncode == 2 and "nenhum arquivo" in result.stderr
    assert run(str(tmp_path / "nao-existe")).returncode == 2


def test_notification_request_before_channel_is_flagged(tmp_path):
    build(tmp_path, {
        "src/lib/push.ts": """import * as Notifications from 'expo-notifications';
export async function enablePush() {
  const current = await Notifications.getPermissionsAsync();
  if (current.granted) return true;
  const { status } = await Notifications.requestPermissionsAsync();
  await Notifications.setNotificationChannelAsync('default', { name: 'Padrão', importance: 4 });
  return status === 'granted';
}""",
        "src/lib/pushOk.ts": """import * as Notifications from 'expo-notifications';
export async function enablePushOk() {
  await Notifications.setNotificationChannelAsync('default', { name: 'Padrão', importance: 4 });
  const current = await Notifications.getPermissionsAsync();
  if (current.granted) return true;
  return (await Notifications.requestPermissionsAsync()).granted;
}""",
    })
    _, hits = onboarding_scan.scan(tmp_path)
    channel = {(h["file"], h["line"]) for h in hits if h["rule"] == "canal-depois-do-pedido"}
    assert channel == {("src/lib/push.ts", 5)}, hits


def test_check_in_neighbor_function_does_not_hide_unchecked_request(tmp_path):
    build(tmp_path, {"src/lib/camera.ts": """import * as ImagePicker from 'expo-image-picker';
export async function cameraAllowed() {
  const { status } = await ImagePicker.getCameraPermissionsAsync();
  return status === 'granted';
}

export async function askCamera() {
  return ImagePicker.requestCameraPermissionsAsync();
}"""})
    _, hits = onboarding_scan.scan(tmp_path)
    assert ("pedido-sem-checar", "src/lib/camera.ts", 8) in rules_at(hits), hits
