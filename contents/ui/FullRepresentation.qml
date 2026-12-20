import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents3

Item {
    id: rep
    property var widget

    function t(key, args) {
        return widget ? widget.tr(key, args) : "";
    }

    Layout.minimumWidth: Kirigami.Units.gridUnit * 17
    Layout.preferredWidth: Kirigami.Units.gridUnit * 21
    Layout.minimumHeight: Kirigami.Units.gridUnit * 8
    Layout.preferredHeight: Kirigami.Units.gridUnit * 20

    function buildModel(groups) {
        var rows = [];
        if (!groups) {
            return rows;
        }
        for (var g = 0; g < groups.length; ++g) {
            var group = groups[g];
            rows.push({
                kind: "header",
                key: group.key,
                title: group.title,
                total: group.total,
                hidden: group.hidden || 0
            });
            var tasks = group.tasks || [];
            for (var i = 0; i < tasks.length; ++i) {
                var t = tasks[i];
                rows.push({
                    kind: "task",
                    id: t.id,
                    projectId: t.projectId,
                    title: t.title,
                    timeLabel: t.timeLabel,
                    priority: t.priority || 0,
                    projectName: t.projectName || "",
                    projectColor: t.projectColor || "#888888",
                    groupKey: group.key
                });
            }
            if ((group.hidden || 0) > 0) {
                rows.push({ kind: "more", key: group.key, hidden: group.hidden });
            }
        }
        return rows;
    }

    function summaryText() {
        var w = widget;
        if (!w || !w.loadedOnce) {
            return "...";
        }
        var c = w.counts || {};
        var parts = [];
        if ((c.today || 0) > 0) {
            parts.push(rep.t("summary.today", [c.today]));
        }
        if ((c.overdue || 0) > 0) {
            parts.push(rep.t("summary.overdue", [c.overdue]));
        }
        if ((c.tomorrow || 0) > 0) {
            parts.push(rep.t("summary.tomorrow", [c.tomorrow]));
        }
        if (parts.length === 0) {
            return rep.t("summary.none");
        }
        return parts.join(" · ");
    }

    function headerColor(key) {
        if (key === "overdue") {
            return Kirigami.Theme.negativeTextColor;
        }
        if (key === "today") {
            return Kirigami.Theme.highlightColor;
        }
        return Kirigami.Theme.textColor;
    }

    function priorityText(p) {
        if (p >= 5) {
            return rep.t("priority.high");
        }
        if (p >= 3) {
            return rep.t("priority.medium");
        }
        if (p >= 1) {
            return rep.t("priority.low");
        }
        return "";
    }

    function priorityColor(p) {
        if (p >= 5) {
            return Kirigami.Theme.negativeTextColor;
        }
        if (p >= 3) {
            return Kirigami.Theme.neutralTextColor;
        }
        return Kirigami.Theme.highlightColor;
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.smallSpacing

        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing

            Kirigami.Icon {
                Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
                Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
                Layout.alignment: Qt.AlignVCenter
                source: "ticktick"
                fallback: "task-complete"
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0

                Text {
                    Layout.fillWidth: true
                    text: "TickTick"
                    font.bold: true
                    color: Kirigami.Theme.textColor
                    elide: Text.ElideRight
                }

                Text {
                    Layout.fillWidth: true
                    text: rep.summaryText()
                    font: Kirigami.Theme.smallFont
                    color: Kirigami.Theme.disabledTextColor
                    elide: Text.ElideRight
                }
            }

            PlasmaComponents3.BusyIndicator {
                Layout.preferredWidth: Kirigami.Units.iconSizes.small
                Layout.preferredHeight: Kirigami.Units.iconSizes.small
                running: rep.widget.loading && rep.widget.loadedOnce
                visible: running
            }

            PlasmaComponents3.ToolButton {
                icon.name: "view-refresh"
                text: rep.t("button.refresh")
                display: PlasmaComponents3.AbstractButton.IconOnly
                enabled: !rep.widget.loading
                onClicked: rep.widget.refresh(true)
            }

            PlasmaComponents3.ToolButton {
                icon.name: "window-new"
                text: rep.t("button.openApp")
                display: PlasmaComponents3.AbstractButton.IconOnly
                onClicked: rep.widget.openTickTick()
            }
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            ColumnLayout {
                anchors.centerIn: parent
                visible: rep.widget.loading && !rep.widget.loadedOnce
                spacing: Kirigami.Units.smallSpacing

                PlasmaComponents3.BusyIndicator {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.preferredWidth: Kirigami.Units.iconSizes.medium
                    Layout.preferredHeight: Kirigami.Units.iconSizes.medium
                    running: parent.visible
                }

                Text {
                    Layout.alignment: Qt.AlignHCenter
                    text: rep.t("loading.tasks")
                    color: Kirigami.Theme.disabledTextColor
                }
            }

            ColumnLayout {
                anchors.centerIn: parent
                width: Math.min(parent.width, Kirigami.Units.gridUnit * 19)
                visible: rep.widget.errorCode.length > 0
                spacing: Kirigami.Units.smallSpacing

                Kirigami.Icon {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.preferredWidth: Kirigami.Units.iconSizes.large
                    Layout.preferredHeight: Kirigami.Units.iconSizes.large
                    source: rep.widget.errorCode === "token_missing" ? "dialog-password" : "dialog-error"
                }

                Text {
                    Layout.fillWidth: true
                    text: rep.widget.errorMessage
                    color: Kirigami.Theme.textColor
                    wrapMode: Text.Wrap
                    horizontalAlignment: Text.AlignHCenter
                }

                Text {
                    Layout.fillWidth: true
                    visible: rep.widget.errorCode === "token_missing"
                    text: rep.t("error.tokenFile")
                    font: Kirigami.Theme.smallFont
                    color: Kirigami.Theme.disabledTextColor
                    wrapMode: Text.Wrap
                    horizontalAlignment: Text.AlignHCenter
                }

                PlasmaComponents3.Button {
                    Layout.alignment: Qt.AlignHCenter
                    text: rep.t("button.retry")
                    icon.name: "view-refresh"
                    onClicked: rep.widget.refresh(true)
                }
            }

            ColumnLayout {
                anchors.centerIn: parent
                width: Math.min(parent.width, Kirigami.Units.gridUnit * 19)
                visible: rep.widget.loadedOnce && rep.widget.errorCode.length === 0 && list.count === 0
                spacing: Kirigami.Units.smallSpacing

                Kirigami.Icon {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.preferredWidth: Kirigami.Units.iconSizes.large
                    Layout.preferredHeight: Kirigami.Units.iconSizes.large
                    source: "task-complete"
                    opacity: 0.7
                }

                Text {
                    Layout.fillWidth: true
                    text: rep.t("empty.noTasks")
                    color: Kirigami.Theme.disabledTextColor
                    wrapMode: Text.Wrap
                    horizontalAlignment: Text.AlignHCenter
                }
            }

            ListView {
                id: list
                anchors.fill: parent
                visible: rep.widget.loadedOnce && rep.widget.errorCode.length === 0 && count > 0
                clip: true
                spacing: Kirigami.Units.smallSpacing
                boundsBehavior: Flickable.StopAtBounds
                model: rep.buildModel(rep.widget.groups)

                QQC2.ScrollBar.vertical: QQC2.ScrollBar {
                    policy: QQC2.ScrollBar.AsNeeded
                }

                delegate: Item {
                    id: row
                    width: ListView.view ? ListView.view.width : 0
                    height: modelData.kind === "header"
                        ? headerRow.implicitHeight + Kirigami.Units.smallSpacing
                        : (modelData.kind === "more"
                            ? moreText.implicitHeight
                            : taskRow.implicitHeight + Kirigami.Units.smallSpacing / 2)

                    RowLayout {
                        id: headerRow
                        visible: modelData.kind === "header"
                        anchors.left: parent.left
                        anchors.right: parent.right
                        spacing: Kirigami.Units.smallSpacing

                        Text {
                            text: modelData.title || ""
                            font.bold: true
                            color: rep.headerColor(modelData.key)
                        }

                        Text {
                            text: modelData.total !== undefined ? modelData.total : ""
                            font: Kirigami.Theme.smallFont
                            color: rep.headerColor(modelData.key)
                            opacity: 0.85
                        }

                        Item {
                            Layout.fillWidth: true
                        }
                    }

                    RowLayout {
                        id: taskRow
                        visible: modelData.kind === "task"
                        anchors.left: parent.left
                        anchors.right: parent.right
                        spacing: Kirigami.Units.smallSpacing

                        Item {
                            id: checkbox
                            Layout.alignment: Qt.AlignTop | Qt.AlignLeft
                            Layout.preferredWidth: Kirigami.Units.gridUnit
                            Layout.preferredHeight: Kirigami.Units.gridUnit

                            Rectangle {
                                anchors.centerIn: parent
                                width: Kirigami.Units.iconSizes.small * 0.85
                                height: width
                                radius: 3
                                color: "transparent"
                                border.width: 1
                                border.color: hoverArea.containsMouse
                                    ? Kirigami.Theme.highlightColor
                                    : Kirigami.Theme.textColor
                            }

                            Kirigami.Icon {
                                anchors.centerIn: parent
                                width: Kirigami.Units.iconSizes.small
                                height: width
                                source: "checkmark"
                                color: Kirigami.Theme.highlightColor
                                visible: hoverArea.containsMouse
                            }

                            PlasmaComponents3.Menu {
                                id: checkboxMenu

                                PlasmaComponents3.MenuItem {
                                    icon.name: "checkmark"
                                    text: rep.t("menu.complete")
                                    onTriggered: rep.widget.applyTaskAction("complete", { id: modelData.id, projectId: modelData.projectId })
                                }

                                PlasmaComponents3.MenuItem {
                                    icon.name: "dialog-cancel"
                                    text: rep.t("menu.wontDo")
                                    onTriggered: rep.widget.applyTaskAction("abandon", { id: modelData.id, projectId: modelData.projectId })
                                }
                            }

                            MouseArea {
                                id: hoverArea
                                anchors.fill: parent
                                hoverEnabled: true
                                acceptedButtons: Qt.LeftButton | Qt.RightButton
                                cursorShape: Qt.PointingHandCursor
                                onClicked: (mouse) => {
                                    if (mouse.button === Qt.RightButton) {
                                        checkboxMenu.popup();
                                    } else {
                                        rep.widget.applyTaskAction("complete", { id: modelData.id, projectId: modelData.projectId });
                                    }
                                }
                            }
                        }

                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0

                            Text {
                                Layout.fillWidth: true
                                text: modelData.title || ""
                                textFormat: Text.PlainText
                                elide: Text.ElideRight
                                maximumLineCount: 1
                                wrapMode: Text.NoWrap
                                color: Kirigami.Theme.textColor
                                font.bold: modelData.priority >= 5
                            }

                            RowLayout {
                                Layout.fillWidth: true
                                spacing: Kirigami.Units.smallSpacing

                                Rectangle {
                                    Layout.preferredWidth: 7
                                    Layout.preferredHeight: 7
                                    Layout.alignment: Qt.AlignVCenter
                                    radius: 3.5
                                    color: modelData.projectColor
                                }

                                Text {
                                    Layout.maximumWidth: Kirigami.Units.gridUnit * 8
                                    text: modelData.projectName || ""
                                    font: Kirigami.Theme.smallFont
                                    color: Kirigami.Theme.disabledTextColor
                                    elide: Text.ElideRight
                                    maximumLineCount: 1
                                }

                                Text {
                                    text: "·"
                                    font: Kirigami.Theme.smallFont
                                    color: Kirigami.Theme.disabledTextColor
                                }

                                Text {
                                    text: modelData.timeLabel || ""
                                    font: Kirigami.Theme.smallFont
                                    color: modelData.groupKey === "overdue"
                                        ? Kirigami.Theme.negativeTextColor
                                        : Kirigami.Theme.disabledTextColor
                                }

                                Item {
                                    Layout.fillWidth: true
                                }

                                Text {
                                    visible: modelData.priority > 0
                                    text: rep.priorityText(modelData.priority)
                                    font: Kirigami.Theme.smallFont
                                    color: rep.priorityColor(modelData.priority)
                                }
                            }
                        }
                    }

                    Text {
                        id: moreText
                        visible: modelData.kind === "more"
                        anchors.left: parent.left
                        anchors.leftMargin: Kirigami.Units.gridUnit + Kirigami.Units.smallSpacing
                        text: modelData.kind === "more" ? rep.t("list.more", [modelData.hidden]) : ""
                        font: Kirigami.Theme.smallFont
                        color: Kirigami.Theme.disabledTextColor
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            visible: rep.widget.loadedOnce
            spacing: Kirigami.Units.smallSpacing

            Text {
                text: rep.widget.lastUpdatedTime.length > 0 ? rep.t("footer.updated", [rep.widget.lastUpdatedTime]) : ""
                font: Kirigami.Theme.smallFont
                color: Kirigami.Theme.disabledTextColor
            }

            Item {
                Layout.fillWidth: true
            }

            Text {
                visible: (rep.widget.counts.total || 0) > 0
                text: rep.t("footer.tasks", [rep.widget.counts.total || 0])
                font: Kirigami.Theme.smallFont
                color: Kirigami.Theme.disabledTextColor
            }
        }

        Text {
            Layout.fillWidth: true
            visible: text.length > 0
            text: rep.widget.actionError.length > 0 ? rep.widget.actionError : rep.widget.warningMessage
            color: rep.widget.actionError.length > 0 ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.neutralTextColor
            font: Kirigami.Theme.smallFont
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }
    }
}
