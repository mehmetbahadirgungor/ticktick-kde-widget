import QtQuick
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasma5support as Plasma5Support

import "i18n.js" as I18n

PlasmoidItem {
    id: root

    readonly property string helperPath: decodeURIComponent(Qt.resolvedUrl("../scripts/ticktick_widget.py").toString().replace(/^file:\/\//, ""))
    readonly property string pythonBin: "/usr/bin/env"
    readonly property string cfgLanguage: String(plasmoid.configuration.language || "auto")
    readonly property string uiLanguage: I18n.resolveLanguage(cfgLanguage, Qt.locale().name)

    readonly property int cfgRefreshInterval: Math.max(30, Number(plasmoid.configuration.refreshInterval) || 120)
    readonly property int cfgDaysAhead: Math.min(13, Math.max(1, Number(plasmoid.configuration.daysAhead) || 7))
    readonly property bool cfgShowOverdue: plasmoid.configuration.showOverdue !== false
    readonly property int cfgMaxPerGroup: Math.max(1, Math.min(50, Number(plasmoid.configuration.maxPerGroup) || 10))

    property var groups: []
    property var counts: ({ overdue: 0, today: 0, tomorrow: 0, upcoming: 0, total: 0 })
    property var rawGroups: []
    property var optimisticRemoved: ({})
    property var pendingActions: ({})
    property bool loading: true
    property bool loadedOnce: false
    property bool ready: false
    property bool dataBusy: false
    property bool refreshQueued: false
    property bool queuedForce: false
    property string errorCode: ""
    property string errorMessage: ""
    property string warningMessage: ""
    property string lastUpdatedTime: ""
    property string actionError: ""

    preferredRepresentation: Plasmoid.formFactor === PlasmaCore.Types.Planar ? fullRepresentation : null

    toolTipMainText: "TickTick"
    toolTipSubText: {
        if (!loadedOnce) {
            return tr("tooltip.loading");
        }
        if (errorCode.length > 0) {
            return errorMessage;
        }
        var c = counts || {};
        return tr("tooltip.summary", [c.today || 0, c.overdue || 0, c.total || 0]);
    }

    fullRepresentation: FullRepresentation { widget: root }
    compactRepresentation: CompactRepresentation { widget: root }

    function shellQuote(value) {
        return "'" + String(value).replace(/'/g, "'\\''") + "'";
    }

    function tr(key, args) {
        return I18n.tr(uiLanguage, key, args || []);
    }

    function helperCommand(args) {
        return pythonBin + " python3 " + shellQuote(helperPath) + " --lang " + shellQuote(uiLanguage) + " " + args;
    }

    function dataCommand(force) {
        var parts = [
            "widget-data",
            "--days-ahead", String(cfgDaysAhead),
            "--show-overdue", cfgShowOverdue ? "1" : "0",
            "--max", String(cfgMaxPerGroup)
        ];
        if (force) {
            parts.push("--force");
        }
        return helperCommand(parts.join(" "));
    }

    function refresh(force) {
        if (dataBusy) {
            refreshQueued = true;
            queuedForce = queuedForce || !!force;
            return;
        }
        dataBusy = true;
        loading = true;
        dataSource.connectSource(dataCommand(!!force));
    }

    function parseOutput(text) {
        var trimmed = String(text || "").trim();
        if (!trimmed) {
            return null;
        }
        try {
            return JSON.parse(trimmed);
        } catch (err) {
            var lines = trimmed.split("\n");
            for (var i = lines.length - 1; i >= 0; --i) {
                var line = lines[i].trim();
                if (line.charAt(0) === "{") {
                    try {
                        return JSON.parse(line);
                    } catch (err2) {
                    }
                }
            }
            return null;
        }
    }

    function applyFilter() {
        var rem = optimisticRemoved || {};
        var raw = rawGroups || [];
        var outGroups = [];
        var newCounts = { overdue: 0, today: 0, tomorrow: 0, upcoming: 0, total: 0 };
        for (var g = 0; g < raw.length; ++g) {
            var grp = raw[g];
            var tasks = grp.tasks || [];
            var kept = [];
            var removedHere = 0;
            for (var i = 0; i < tasks.length; ++i) {
                if (rem[tasks[i].id]) {
                    removedHere++;
                } else {
                    kept.push(tasks[i]);
                }
            }
            var total = Math.max(0, (Number(grp.total) || 0) - removedHere);
            if (Object.prototype.hasOwnProperty.call(newCounts, grp.key)) {
                newCounts[grp.key] = total;
            }
            if (total <= 0) {
                continue;
            }
            outGroups.push({
                key: grp.key,
                title: grp.title,
                total: total,
                hidden: Math.max(0, total - kept.length),
                tasks: kept
            });
        }
        newCounts.total = newCounts.overdue + newCounts.today + newCounts.tomorrow + newCounts.upcoming;
        groups = outGroups;
        counts = newCounts;
    }

    function setOptimisticRemoved(taskId, removed) {
        var next = {};
        for (var key in optimisticRemoved) {
            if (key !== taskId) {
                next[key] = optimisticRemoved[key];
            }
        }
        if (removed) {
            next[taskId] = true;
        }
        optimisticRemoved = next;
        applyFilter();
    }

    function pruneOptimistic(raw) {
        var rem = optimisticRemoved || {};
        var present = {};
        for (var g = 0; g < raw.length; ++g) {
            var tasks = raw[g].tasks || [];
            for (var i = 0; i < tasks.length; ++i) {
                present[tasks[i].id] = true;
            }
        }
        var changed = false;
        for (var id in rem) {
            if (!present[id] && !pendingActions[id]) {
                delete rem[id];
                changed = true;
            }
        }
        if (changed) {
            optimisticRemoved = rem;
        }
    }

    function handleDataOutput(text) {
        var result = parseOutput(text);
        if (!result) {
            if (!loadedOnce) {
                errorCode = "helper";
                errorMessage = tr("error.helperResponse");
            }
            return;
        }
        loadedOnce = true;
        if (result.ok) {
            rawGroups = result.groups || [];
            pruneOptimistic(rawGroups);
            applyFilter();
            lastUpdatedTime = result.generatedAtTime || "";
            warningMessage = result.warning || "";
            errorCode = "";
            errorMessage = "";
        } else {
            rawGroups = [];
            optimisticRemoved = ({});
            pendingActions = ({});
            groups = [];
            counts = { overdue: 0, today: 0, tomorrow: 0, upcoming: 0, total: 0 };
            errorCode = result.error || "error";
            errorMessage = result.message || tr("error.unknown");
            warningMessage = "";
        }
    }

    function applyTaskAction(action, task) {
        if (!task || !task.id || !task.projectId) {
            return;
        }
        if (pendingActions[task.id]) {
            return;
        }
        if (action !== "complete" && action !== "abandon") {
            return;
        }
        if (!/^[A-Za-z0-9_-]+$/.test(task.id) || !/^[A-Za-z0-9_-]+$/.test(task.projectId)) {
            actionError = tr("error.invalidTaskId");
            actionErrorTimer.restart();
            return;
        }
        pendingActions[task.id] = action;
        actionError = "";
        setOptimisticRemoved(task.id, true);
        var cmd = helperCommand(action + " " + shellQuote(task.projectId) + " " + shellQuote(task.id));
        actionSource.connectSource(cmd);
    }

    function handleActionResult(text) {
        var result = parseOutput(text);
        if (!result) {
            pendingActions = ({});
            optimisticRemoved = ({});
            applyFilter();
            actionError = tr("error.actionInvalidResponse");
            actionErrorTimer.restart();
            refresh(true);
            return;
        }
        var taskId = result.taskId || result.completed || result.abandoned || "";
        if (taskId) {
            delete pendingActions[taskId];
        }
        if (result.ok) {
            warningMessage = "";
            refresh(true);
        } else if (result.error === "auth" || result.error === "token_missing") {
            pendingActions = ({});
            optimisticRemoved = ({});
            rawGroups = [];
            groups = [];
            counts = { overdue: 0, today: 0, tomorrow: 0, upcoming: 0, total: 0 };
            errorCode = result.error;
            errorMessage = result.message || tr("error.auth");
            warningMessage = "";
        } else {
            if (taskId) {
                setOptimisticRemoved(taskId, false);
            } else {
                optimisticRemoved = ({});
                applyFilter();
            }
            actionError = result.message || tr("error.taskUpdate");
            actionErrorTimer.restart();
        }
    }

    function openTickTick() {
        actionError = "";
        appSource.connectSource(helperCommand("open-app"));
    }

    Plasma5Support.DataSource {
        id: dataSource
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => {
            dataSource.disconnectSource(source);
            root.handleDataOutput(data.stdout || "");
            root.dataBusy = false;
            if (root.refreshQueued) {
                var force = root.queuedForce;
                root.refreshQueued = false;
                root.queuedForce = false;
                root.refresh(force);
            } else {
                root.loading = false;
            }
        }
    }

    Plasma5Support.DataSource {
        id: actionSource
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => {
            actionSource.disconnectSource(source);
            root.handleActionResult(data.stdout || "");
        }
    }

    Plasma5Support.DataSource {
        id: appSource
        engine: "executable"
        connectedSources: []
        onNewData: (source, data) => {
            appSource.disconnectSource(source);
            var result = root.parseOutput(data.stdout || "");
            if (result && !result.ok) {
                root.actionError = result.message || root.tr("error.openApp");
                actionErrorTimer.restart();
            }
        }
    }

    Timer {
        id: actionErrorTimer
        interval: 6000
        repeat: false
        onTriggered: root.actionError = ""
    }

    Timer {
        interval: root.cfgRefreshInterval * 1000
        running: true
        repeat: true
        onTriggered: root.refresh(false)
    }

    Component.onCompleted: {
        root.ready = true;
        root.refresh(true);
    }

    onCfgDaysAheadChanged: if (root.ready) root.refresh(true)
    onCfgShowOverdueChanged: if (root.ready) root.refresh(true)
    onCfgMaxPerGroupChanged: if (root.ready) root.refresh(true)
    onCfgRefreshIntervalChanged: if (root.ready) root.refresh(true)
    onUiLanguageChanged: if (root.ready) root.refresh(true)
}
