"""Tests for the ceo-mobile-qa tools. Run from scripts/: python -m pytest -q tests"""
import json
import os
import re
import subprocess
import sys
import textwrap

import pytest

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.dirname(SCRIPTS)
sys.path.insert(0, SCRIPTS)

import lint_report  # noqa: E402
import map_flows  # noqa: E402
import map_realtime  # noqa: E402
import search  # noqa: E402
import sim_session  # noqa: E402


# ---------- fixtures: a tiny Expo app + a tiny Phoenix server, generated at test time ----------

def make_mobile(root):
    app = os.path.join(root, "mobile")
    os.makedirs(os.path.join(app, "app", "(tabs)"))
    os.makedirs(os.path.join(app, "app", "order"))
    os.makedirs(os.path.join(app, "src", "lib"))
    os.makedirs(os.path.join(app, "src", "features", "chat"))
    open(os.path.join(app, "package.json"), "w").write('{"name":"m","dependencies":{"expo-router":"~6.0.0","phoenix":"1.8.0"}}')
    open(os.path.join(app, "app", "_layout.tsx"), "w").write("export default function L(){return null}")
    open(os.path.join(app, "app", "(tabs)", "index.tsx"), "w").write(textwrap.dedent("""
        import { Button, Pressable } from 'react-native';
        export default function Home() {
          const m = useMutation({ mutationFn: joinOrder });
          return (<>
            <Pressable onPress={() => m.mutate()} testID="join">Confirmar pedido</Pressable>
            <Button title="Sair" onPress={logout} />
          </>);
        }
    """))
    open(os.path.join(app, "app", "order", "[id].tsx"), "w").write(textwrap.dedent("""
        export default function OrderScreen() {
          const { isPending, error } = useQuery({ queryKey: ['order'] });
          if (isPending) return <Spinner/>;
          if (error) return <Text>erro</Text>;
          return <Pressable onPress={send} accessibilityLabel="Adicionar item"/>;
        }
    """))
    open(os.path.join(app, "src", "lib", "socket.ts"), "w").write(textwrap.dedent("""
        import { Socket } from 'phoenix';
        export const socket = new Socket(url, { params: { token } });
        export function joinOrder(id) {
          const channel = socket.channel(`order:${id}`, {});
          channel.on('status_changed', onStatus);
          channel.on("item_added", onItem);
          channel.on('presence_state', onState);
          channel.push('join_order', { id });
          channel.push("add_item", payload);
          return channel;
        }
    """))
    open(os.path.join(app, "src", "features", "chat", "chat.tsx"), "w").write(textwrap.dedent("""
        channel.on('message_new', add);
        channel.push('message_send', body);
    """))
    return app


def make_server(root):
    srv = os.path.join(root, "server")
    os.makedirs(os.path.join(srv, "lib", "app_web", "channels"))
    open(os.path.join(srv, "mix.exs"), "w").write('defmodule App.MixProject do\n  use Mix.Project\nend\n')
    open(os.path.join(srv, "lib", "app_web", "channels", "user_socket.ex"), "w").write(textwrap.dedent("""
        defmodule AppWeb.UserSocket do
          use Phoenix.Socket
          channel "order:*", AppWeb.OrderChannel
          channel "chat:*", AppWeb.ChatChannel
          def connect(%{"token" => token}, socket, _info), do: {:ok, socket}
          def id(socket), do: "user_socket:#{socket.assigns.user_id}"
        end
    """))
    open(os.path.join(srv, "lib", "app_web", "channels", "order_channel.ex"), "w").write(textwrap.dedent("""
        defmodule AppWeb.OrderChannel do
          use AppWeb, :channel
          def join("order:" <> id, _payload, socket), do: {:ok, socket}
          def handle_in("join_order", %{"id" => id}, socket) do
            broadcast!(socket, "order_created", %{id: id})
            {:reply, :ok, socket}
          end
          def handle_in("add_item", payload, socket) do
            push(socket, "item_added", payload)
            {:noreply, socket}
          end
          def handle_in("update_status", payload, socket) do
            broadcast(socket, "status_changed", payload)
            {:noreply, socket}
          end
        end
    """))
    open(os.path.join(srv, "lib", "app_web", "channels", "chat_channel.ex"), "w").write(textwrap.dedent("""
        defmodule AppWeb.ChatChannel do
          use AppWeb, :channel
          def join("chat:" <> _, _p, socket), do: {:ok, socket}
          def handle_in("message_send", body, socket) do
            broadcast!(socket, "message_new", body)
            {:noreply, socket}
          end
        end
    """))
    return srv


# ---------- map_flows ----------

def test_map_flows_lists_screens_actions_and_states(tmp_path):
    app = make_mobile(str(tmp_path))
    result = map_flows.scan(app)
    routes = {r["route"] for r in result["screens"]}
    assert "/(tabs)/" in routes or "/" in routes
    assert any(r["route"].startswith("/order/[id]") for r in result["screens"])
    home = next(r for r in result["screens"] if r["file"].endswith("index.tsx"))
    labels = {a["label"] for a in home["actions"]}
    assert "Confirmar pedido" in labels and "Sair" in labels
    assert any(a["mutation"] for a in home["actions"]), "join action should be flagged as a mutation"
    klass = next(r for r in result["screens"] if "[id]" in r["file"])
    assert klass["states"]["loading"] and klass["states"]["error"]
    assert not home["states"]["error"]


def test_map_flows_follows_reexport_alias_and_local_imports(tmp_path):
    repo = tmp_path / "loja"
    (repo / "src" / "app" / "(tabs)").mkdir(parents=True)
    (repo / "src" / "screens" / "cart" / "components").mkdir(parents=True)
    (repo / "src" / "components").mkdir(parents=True)
    (repo / "tsconfig.json").write_text('{\n  // comment\n  "compilerOptions": {"paths": {"~/*": ["./src/*"],},},\n}')
    (repo / "src" / "app" / "(tabs)" / "cart.tsx").write_text('export { default } from "~/screens/cart/cart-screen";\n')
    (repo / "src" / "app" / "(tabs)" / "orders.tsx").write_text(
        'import OrdersScreen from "@/screens/cart/orders-screen";\nexport default OrdersScreen;\n')
    (repo / "src" / "screens" / "cart" / "cart-screen.tsx").write_text(textwrap.dedent("""
        import { ItemRow } from "./components/item-row";
        import { Header } from "~/components/header";
        export default function CartScreen() {
          return <Pressable onPress={() => checkout.mutate()}><Text>Finalizar pedido</Text></Pressable>;
        }
    """))
    (repo / "src" / "screens" / "cart" / "components" / "item-row.tsx").write_text(
        '<Pressable onPress={remove} accessibilityLabel="Remover item"/>\n')
    (repo / "src" / "components" / "header.tsx").write_text('<Pressable onPress={back}><Text>Voltar</Text></Pressable>\n')
    (repo / "src" / "screens" / "cart" / "orders-screen.tsx").write_text(
        '<Pressable onPress={() => {}}>{open ? (<Text>Fechar</Text>) : (<Text>Abrir pedido</Text>)}</Pressable>\n')
    screens = {s["route"]: s for s in map_flows.scan(str(repo))["screens"]}
    cart = screens["/(tabs)/cart"]
    assert cart["file"] == "src/screens/cart/cart-screen.tsx" and cart["route_file"] == "src/app/(tabs)/cart.tsx"
    labels = {a["label"]: a["file"] for a in cart["actions"]}
    assert labels["Finalizar pedido"] == "src/screens/cart/cart-screen.tsx"
    assert labels["Remover item"] == "src/screens/cart/components/item-row.tsx"  # one level, same folder
    assert "Voltar" not in labels  # shared component outside the screen folder: not repeated on every screen
    orders = screens["/(tabs)/orders"]
    assert orders["file"] == "src/screens/cart/orders-screen.tsx"  # import + export default, `@/` fallback to src/
    assert [a["label"] for a in orders["actions"]] == ["Fechar"]  # `) : (` is code, not a label


def test_map_flows_matrix_has_one_row_per_action_and_sad_path(tmp_path):
    app = make_mobile(str(tmp_path))
    rows = map_flows.matrix(map_flows.scan(app))
    joins = [r for r in rows if r["action"] == "Confirmar pedido"]
    paths = {r["path"] for r in joins}
    assert {"feliz", "duplo-toque", "sem-rede"} <= paths


def test_map_flows_navigation_is_not_a_write(tmp_path):
    app = tmp_path / "nav"
    (app / "app").mkdir(parents=True)
    (app / "app" / "index.tsx").write_text(textwrap.dedent("""
        export default function Home() {
          const save = useMutation({ mutationFn: api.post });
          return (<View>
            <Pressable onPress={() => router.push("/(tabs)/perfil")}><Text>Perfil</Text></Pressable>
            <Pressable onPress={() => router.replace("/login")}><Text>Trocar</Text></Pressable>
            <Pressable onPress={() => router.back()}><Text>Voltar</Text></Pressable>
            <Pressable onPress={() => navigation.navigate("Loja")}><Text>Loja</Text></Pressable>
            <Link href="/ajuda"><Text>Ajuda</Text></Link>
            <Pressable onPress={() => { save.mutate(); router.back(); }}><Text>Salvar</Text></Pressable>
            <Pressable onPress={() => channel.push("add_item", {})}><Text>Adicionar</Text></Pressable>
          </View>);
        }
    """))
    actions = {a["label"]: a for a in map_flows.scan(str(app))["screens"][0]["actions"]}
    for label in ("Perfil", "Trocar", "Voltar", "Loja", "Ajuda"):
        assert actions[label]["navigation"] and not actions[label]["mutation"], label
    assert actions["Salvar"]["mutation"] and not actions["Salvar"]["navigation"]
    assert actions["Adicionar"]["mutation"]
    rows = map_flows.matrix(map_flows.scan(str(app)))
    assert {r["path"] for r in rows if r["action"] == "Perfil"} == {"navegacao"}
    assert {"duplo-toque", "sem-rede"} <= {r["path"] for r in rows if r["action"] == "Salvar"}


def test_map_flows_cli_json(tmp_path):
    app = make_mobile(str(tmp_path))
    out = subprocess.run([sys.executable, os.path.join(SCRIPTS, "map_flows.py"), app, "--json"], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout)
    assert data["screens"] and data["matrix"]


# ---------- map_realtime ----------

def test_map_realtime_pairs_events_and_flags_gaps(tmp_path):
    app = make_mobile(str(tmp_path))
    srv = make_server(str(tmp_path))
    result = map_realtime.scan(app, srv)
    assert {"order:*", "chat:*"} <= set(result["topics"])
    # server pushes item_added and the mobile listens: paired
    assert "item_added" in result["paired_server_to_mobile"]
    # server broadcasts order_created but nobody listens on mobile
    assert "order_created" in result["server_events_without_listener"]
    # mobile listens presence_state, which Phoenix.Presence emits (not a gap)
    assert "presence_state" not in result["mobile_listeners_without_server_event"]
    # mobile pushes join_order / add_item / message_send and the server handles all three
    assert result["mobile_pushes_without_handler"] == []
    # server handles update_status but the mobile never pushes it (another actor does)
    assert "update_status" in result["handlers_without_mobile_push"]


def test_map_realtime_ignores_router_pubsub_topics_emitters_and_comments(tmp_path):
    app = make_mobile(str(tmp_path))
    srv = make_server(str(tmp_path))
    open(os.path.join(app, "src", "features", "nav.tsx"), "w").write(textwrap.dedent("""
        router.push("/(shop)/orders");
        items.push("x");
        authEmitter.on("auth:logout", cb);
        emitter.emit("auth:logout");
        const ordersCh = socket.channel(`orders:${id}`, {});
        ordersCh?.on("order_shipped", onShip);
        this.channel.push("order_cancel", {});
    """))
    open(os.path.join(srv, "lib", "app_web", "orders.ex"), "w").write(textwrap.dedent("""
        defmodule App.Orders do
          # Endpoint.broadcast(socket_id, "disconnect", %{}) would kill the socket
          def ship(order) do
            Phoenix.PubSub.broadcast(
              App.PubSub,
              "orders:#{order.id}",
              {:order_shipped, order}
            )
          end
          def handle_info({:order_shipped, o}, socket), do: {:noreply, push(socket, "order_shipped", o)}
        end
    """))
    result = map_realtime.scan(app, srv)
    assert "/(shop)/orders" not in result["mobile_pushes"] and "x" not in result["mobile_pushes"]
    assert "auth:logout" not in result["mobile_listeners"]
    assert "orders:#{order.id}" not in result["server_emits"]  # PubSub topic, not an event
    assert "disconnect" not in result["server_emits"]  # only in a comment
    assert "order_shipped" in result["paired_server_to_mobile"]  # receiver assigned from socket.channel(
    assert result["mobile_pushes_without_handler"] == ["order_cancel"]  # this.channel is a channel


def test_map_realtime_matrix_targets_two_actors(tmp_path):
    app = make_mobile(str(tmp_path))
    srv = make_server(str(tmp_path))
    rows = map_realtime.matrix(map_realtime.scan(app, srv))
    q = next(r for r in rows if r["event"] == "status_changed")
    assert q["actor_b"] == "phx_actor"  # only another actor can trigger it
    assert "B41" in q["bugs"] or "B43" in q["bugs"]


def test_map_realtime_exit_code_is_the_same_in_text_and_json(tmp_path):
    (tmp_path / "m").mkdir()
    (tmp_path / "s").mkdir()
    codes = {flag: map_realtime.main([str(tmp_path / "m"), str(tmp_path / "s"), *flag]) for flag in ((), ("--json",))}
    assert codes[()] == codes[("--json",)] == 1


# ---------- sim_session (fake xcrun) ----------

@pytest.fixture
def fake_xcrun(tmp_path, monkeypatch):
    log = tmp_path / "xcrun.log"
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"devices": {}}))
    script = tmp_path / "xcrun"
    script.write_text(textwrap.dedent(f"""\
        #!/usr/bin/env python3
        import json, sys, uuid
        args = sys.argv[1:]
        open({str(log)!r}, "a").write(" ".join(args) + "\\n")
        state = json.load(open({str(state)!r}))
        if args[:2] == ["simctl", "list"]:
            devs = [{{"udid": u, "name": d["name"], "state": d["state"], "isAvailable": True}} for u, d in state["devices"].items()]
            print(json.dumps({{"devices": {{"com.apple.CoreSimulator.SimRuntime.iOS-26-0": devs}},
                              "devicetypes": [{{"identifier": "com.apple.CoreSimulator.SimDeviceType.iPhone-17", "name": "iPhone 17"}}],
                              "runtimes": [{{"identifier": "com.apple.CoreSimulator.SimRuntime.iOS-26-0", "name": "iOS 26.0", "isAvailable": True}}]}}))
        elif args[:2] == ["simctl", "create"]:
            u = str(uuid.uuid4()).upper(); state["devices"][u] = {{"name": args[2], "state": "Shutdown"}}; print(u)
        elif args[:2] == ["simctl", "boot"]:
            state["devices"][args[2]]["state"] = "Booted"
        elif args[:2] == ["simctl", "shutdown"]:
            for u in ([args[2]] if args[2] != "all" else list(state["devices"])):
                state["devices"][u]["state"] = "Shutdown"
        elif args[:2] == ["simctl", "delete"]:
            state["devices"].pop(args[2], None)
        json.dump(state, open({str(state)!r}, "w"))
    """))
    script.chmod(0o755)
    monkeypatch.setattr(sim_session, "XCRUN", str(script))
    return log


def test_sim_session_creates_prefixed_devices_and_cleans_only_its_own(fake_xcrun, tmp_path):
    session = sim_session.Session(prefix="ceo-", artifacts=str(tmp_path / "runs"))
    a = session.create("papelA", device_type="iPhone 17", runtime="iOS 26.0", boot=True)
    b = session.create("papelB", device_type="iPhone 17", runtime="iOS 26.0", boot=False)
    names = {d["name"] for d in sim_session.list_devices()}
    assert session.session and {f"ceo-{session.session}-papelA", f"ceo-{session.session}-papelB"} <= names
    # a device that is not ours must survive cleanup
    subprocess.run([sim_session.XCRUN, "simctl", "create", "Meu iPhone", "x", "y"], check=True)
    (tmp_path / "runs" / "keep").mkdir(parents=True, exist_ok=True)
    (tmp_path / "runs" / "patches").mkdir(parents=True, exist_ok=True)
    (tmp_path / "runs" / "old.mov").write_bytes(b"0")
    (tmp_path / "runs" / "keep" / "bug-00-12.mov").write_bytes(b"0")
    (tmp_path / "runs" / "patches" / "fix.diff").write_bytes(b"0")
    removed = session.cleanup()
    assert set(removed["devices"]) == {a, b}
    assert [os.path.basename(p) for p in removed["artifacts"]] == ["old.mov"]
    assert {d["name"] for d in sim_session.list_devices()} == {"Meu iPhone"}
    assert not (tmp_path / "runs" / "old.mov").exists()
    assert (tmp_path / "runs" / "keep" / "bug-00-12.mov").exists() and (tmp_path / "runs" / "patches" / "fix.diff").exists()


def test_sim_session_cleanup_keeps_what_was_already_in_artifacts(fake_xcrun, tmp_path):
    runs = tmp_path / "runs"
    runs.mkdir()
    (runs / "projeto.txt").write_text("do projeto")  # the project's own runs/ before the session
    session = sim_session.Session(prefix="ceo-", artifacts=str(runs))
    session.create("a", device_type="iPhone 17", runtime="iOS 26.0", boot=False)
    (runs / "clip.mov").write_bytes(b"0")
    removed = session.cleanup()
    assert [os.path.basename(p) for p in removed["artifacts"]] == ["clip.mov"]
    assert (runs / "projeto.txt").exists()
    # without the marker written by create, cleanup touches no file
    (runs / "outro.mov").write_bytes(b"0")
    assert session.cleanup()["artifacts"] == [] and (runs / "outro.mov").exists()


def test_sim_session_cleanup_spares_another_sessions_devices(fake_xcrun, tmp_path):
    one = sim_session.Session(artifacts=str(tmp_path / "um"), max_devices=4)
    two = sim_session.Session(artifacts=str(tmp_path / "dois"), max_devices=4)
    mine = one.create("admin", device_type="iPhone 17", runtime="iOS 26.0", boot=True)
    theirs = two.create("admin", device_type="iPhone 17", runtime="iOS 26.0", boot=True)
    assert one.session != two.session
    # a new Session object (next CLI call) finds its id in the marker
    again = sim_session.Session(artifacts=str(tmp_path / "um"))
    assert again.session == one.session
    assert again.cleanup()["devices"] == [mine]
    assert [d["udid"] for d in sim_session.list_devices()] == [theirs]
    # a lost marker: --session cleans the old session by the id in the device name
    os.remove(tmp_path / "dois" / sim_session.MARKER)
    assert sim_session.Session(artifacts=str(tmp_path / "dois")).cleanup()["devices"] == []
    assert sim_session.Session(artifacts=str(tmp_path / "dois"), session=two.session).cleanup()["devices"] == [theirs]


def test_sim_session_default_artifacts_folder_is_under_dot_ceo():
    assert sim_session.DEFAULT_ARTIFACTS == os.path.join(".ceo", "mobile-qa")
    assert sim_session.Session().artifacts == sim_session.DEFAULT_ARTIFACTS


def test_sim_session_refuses_dangerous_artifacts_folder(fake_xcrun, tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "src" / "app.ts").write_text("x")
    monkeypatch.chdir(repo / "src")
    for bad in [".", "..", str(repo)]:  # inside tmp_path: a regression here can only wipe the fixture
        with pytest.raises(ValueError):
            sim_session.Session(artifacts=bad).cleanup()
        assert sim_session.main(["cleanup", "--artifacts", bad]) == 2
    assert (repo / "src" / "app.ts").exists()
    for bad in ["/", os.path.expanduser("~")]:  # only the check, never a real cleanup of these
        with pytest.raises(ValueError):
            sim_session.check_artifacts(bad)


def test_sim_session_refuses_more_than_max(fake_xcrun, tmp_path):
    session = sim_session.Session(prefix="ceo-", artifacts=str(tmp_path / "r"), max_devices=1)
    session.create("a", device_type="iPhone 17", runtime="iOS 26.0")
    with pytest.raises(sim_session.TooManySimulators):
        session.create("b", device_type="iPhone 17", runtime="iOS 26.0")


def test_sim_session_plan_is_dry_run(fake_xcrun, tmp_path):
    out = subprocess.run([sys.executable, os.path.join(SCRIPTS, "sim_session.py"), "plan", "--roles", "admin,user", "--ram-gb", "16"],
                         capture_output=True, text=True, env={**os.environ, "CEO_XCRUN": sim_session.XCRUN})
    assert out.returncode == 0, out.stderr
    assert "1 simulador" in out.stdout and "phx_actor" in out.stdout
    assert not fake_xcrun.exists() or fake_xcrun.read_text().count("create") == 0


def test_sim_session_plan_two_simulators_only_when_asked():
    assert sim_session.plan(["admin", "user"], 16).startswith("RAM 16 GB: 1 simulador")
    assert sim_session.plan(["admin", "user"], 16, max_devices=2).startswith("RAM 16 GB: 2 simulador")
    assert sim_session.plan(["admin", "user"], 32).startswith("RAM 32 GB: 2 simulador")


# ---------- video_frames (ffmpeg optional) ----------

def test_video_frames_builds_commands_without_running():
    import video_frames
    cmds = video_frames.commands("bug.mp4", "out", threshold=0.3)
    joined = " ".join(" ".join(c) for c in cmds)
    assert ("-fps_mode vfr" in joined) != ("-vsync vfr" in joined)  # exactly one, chosen by the local ffmpeg
    assert "scene" in joined and "tile=" in joined


@pytest.mark.skipif(subprocess.run(["which", "ffmpeg"], capture_output=True).returncode != 0, reason="no ffmpeg")
def test_video_frames_extracts_scene_changes(tmp_path):
    import video_frames
    video = tmp_path / "v.mp4"
    # 2 s of red then 2 s of blue: exactly one scene change
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=red:s=64x64:d=2", "-f", "lavfi", "-i",
                    "color=blue:s=64x64:d=2", "-filter_complex", "[0][1]concat=n=2:v=1", "-pix_fmt", "yuv420p", str(video)], check=True)
    result = video_frames.extract(str(video), str(tmp_path / "out"), threshold=0.3)
    assert len(result["scene_frames"]) >= 1
    assert os.path.exists(result["contact_sheet"])
    assert result["scene_times"][0] == pytest.approx(2.0, abs=0.2)


@pytest.mark.skipif(subprocess.run(["which", "ffmpeg"], capture_output=True).returncode != 0, reason="no ffmpeg")
def test_video_frames_drops_frames_of_a_previous_run(tmp_path):
    import video_frames
    out = tmp_path / "out"
    out.mkdir()
    for n in range(1, 6):
        (out / f"sc_{n:03d}.png").write_bytes(b"old")  # previous run, more scenes than this video
    (out / "notes.txt").write_text("keep")
    video = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=red:s=64x64:d=2", "-f", "lavfi", "-i",
                    "color=blue:s=64x64:d=2", "-filter_complex", "[0][1]concat=n=2:v=1", "-pix_fmt", "yuv420p", str(video)], check=True)
    result = video_frames.extract(str(video), str(out), threshold=0.3)
    assert len(result["scene_frames"]) == len(result["scene_times"]) < 5
    assert all(open(f, "rb").read() != b"old" for f in result["scene_frames"])
    assert (out / "notes.txt").exists()


# ---------- phx_actor (node, fake ws server) ----------

@pytest.mark.skipif(subprocess.run(["which", "node"], capture_output=True).returncode != 0, reason="no node")
def test_phx_actor_joins_pushes_and_records_events(tmp_path):
    out = subprocess.run(["node", os.path.join(SCRIPTS, "tests", "fake_phoenix.mjs"), os.path.join(SCRIPTS, "phx_actor.mjs")],
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr + out.stdout
    log = json.loads(out.stdout.strip().splitlines()[-1])
    assert log["joined"] == "order:1"
    assert log["pushed"][0]["event"] == "add_item" and log["pushed"][0]["status"] == "ok"
    assert any(e["event"] == "status_changed" for e in log["received"])
    assert log["script_steps_ok"] >= 2


@pytest.mark.skipif(subprocess.run(["which", "node"], capture_output=True).returncode != 0, reason="no node")
def test_phx_actor_one_event_does_not_satisfy_two_waits():
    script = json.dumps([{"wait": "status_changed", "timeout": 2000}, {"wait": "status_changed", "timeout": 1000}])
    out = subprocess.run(["node", os.path.join(SCRIPTS, "tests", "fake_phoenix.mjs"), os.path.join(SCRIPTS, "phx_actor.mjs"), script],
                         capture_output=True, text=True, timeout=60)
    log = json.loads(out.stdout.strip().splitlines()[-1])
    assert out.returncode == 1, log
    assert log["script_steps_ok"] == 1 and "timeout waiting status_changed" in log["errors"][0]


# ---------- search / lint / packaging ----------

def test_search_finds_double_tap_bug():
    hits = search.search("toque duplo duplicado", domains=["bugs"], limit=3)
    assert hits and hits[0]["id"] == "B01"


def test_search_examples_documented_in_reference_07_return_the_ids_shown():
    ref = open(os.path.join(SKILL, "references", "07-analise-de-bug-video-e-imagem.md"), encoding="utf-8").read()
    examples = re.findall(r'search\.py "([^"]+)" --domain (\w+)\s+# → ([B0-9, ]+)', ref)
    assert len(examples) >= 4
    for query, domain, ids in examples:
        expected = [i.strip() for i in ids.split(",")]
        got = [h["id"] for h in search.search(query, domains=[domain], limit=len(expected))]
        assert got == expected, (query, got)


def test_search_finds_simctl_recipe():
    hits = search.search("gravar video simulador", domains=["recipes"], limit=3)
    assert any(h["id"] == "T16" for h in hits)


def test_lint_accepts_good_bug_report():
    good = (
        "**Veredito:** fluxo principal passa; 2 bugs reproduzidos.\n"
        "- **P0** Pedido enviado duas vezes com toque duplo [repro: B01, flow double-tap.yaml] `src/lib/socket.ts:9`\n"
        "- **P1** Sheet não fecha após erro [video: runs/sheet.mov 00:12]\n"
    )
    assert lint_report.lint(good, max_words=400) == []


def test_lint_rejects_bug_without_evidence_and_em_dash():
    bad = "- **P0** O app trava às vezes — precisa investigar\n"
    rules = {r for _, r, _ in lint_report.lint(bad, max_words=400)}
    assert {"no-evidence", "em-dash"} <= rules


def test_every_file_cited_in_skill_md_exists():
    skill_md = open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()
    cited = set(re.findall(r"`((?:references|scripts|data|assets|agents)/[\w./-]+)`", skill_md))
    assert cited, "SKILL.md cites no bundled file"
    missing = [c for c in cited if not os.path.exists(os.path.join(SKILL, c))]
    assert missing == []
    names = os.listdir(os.path.join(SKILL, "references"))
    for short in set(re.findall(r"`(\d\d-[\w-]+\.md)`", skill_md)):
        assert short in names, short


def test_data_rows_have_sources_and_unique_ids():
    import csv
    for name in ("bugs", "recipes", "tours"):
        rows = list(csv.DictReader(open(os.path.join(SKILL, "data", f"{name}.csv"), encoding="utf-8")))
        ids = [r["id"] for r in rows]
        assert len(ids) == len(set(ids)), name
        assert all(r["source"].strip() for r in rows), name


def test_maestro_templates_are_valid_yaml_and_use_env():
    import yaml  # type: ignore
    folder = os.path.join(SKILL, "assets", "maestro")
    files = [f for f in os.listdir(folder) if f.endswith(".yaml")]
    assert len(files) >= 6
    for f in files:
        docs = list(yaml.safe_load_all(open(os.path.join(folder, f), encoding="utf-8")))
        assert docs[0].get("appId") == "${APP_ID}", f
        assert isinstance(docs[1], list) and docs[1], f
