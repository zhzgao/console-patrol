"""Detection rules for Ant Design components."""

from ..rules.base import DetectionRule, Severity, build_pattern

ANTD_RULES = [
    # P0: useForm not connected to Form context
    DetectionRule(
        id="antd-useForm-unhooked",
        name="Ant Design useForm not connected to Form",
        severity=Severity.P1,
        patterns=[
            build_pattern(r"Warning: \[antd: form\] useForm\.getFieldValue\(\) .* not been called yet"),
            build_pattern(r"Warning: \[antd\] Form\.useForm\(\) .* not hooked to a Form component"),
        ],
        message_template="Ant Design form methods called outside Form context",
        suggestion="Use a controlled Form component or store form values in state. "
                   "Instead of form.getFieldValue() in render, use selectedRecord?.field.",
        framework="antd",
        documentation="https://ant.design/components/form/#FAQ",
    ),

    # P1: Static modal methods in React 18+
    DetectionRule(
        id="antd-modal-context",
        name="Ant Design static modal in React 18",
        severity=Severity.P1,
        patterns=[
            build_pattern(r"\[antd: Modal\] Static function can not consume context"),
        ],
        message_template="Modal.staticFunction cannot access context in React 18",
        suggestion="Use controlled Modal with `open` prop instead of Modal.confirm() or Modal.info().",
        framework="antd",
        documentation="https://ant.design/components/modal/#FAQ",
    ),

    # P1: Tree component missing keys
    DetectionRule(
        id="antd-tree-missing-keys",
        name="Ant Design Tree missing follow keys",
        severity=Severity.P1,
        patterns=[
            build_pattern(r"\[antd: Tree\] missing follow keys:\s*['\"]?(\*)['\"]?"),
        ],
        message_template="Tree component contains wildcard '*' in checkedKeys",
        suggestion="Filter out '*' from checkedKeys: checkedKeys.filter(k => k !== '*')",
        framework="antd",
        documentation="https://ant.design/components/tree",
    ),

    # P1: DatePicker isBetween needs plugin
    DetectionRule(
        id="antd-datepicker-isbetween",
        name="Ant Design DatePicker isBetween error",
        severity=Severity.P1,
        patterns=[
            build_pattern(r"isBetween is not a function"),
            build_pattern(r"dayjs\.prototype\.isBetween"),
        ],
        message_template="dayjs isBetween plugin not imported",
        suggestion="Import the plugin: import isBetween from 'dayjs/plugin/isBetween' and extend: dayjs.extend(isBetween)",
        framework="antd",
    ),

    # P2: Cascader placeholder
    DetectionRule(
        id="antd-cascader-changeOnSelect",
        name="Ant Design Cascader changeOnSelect usage",
        severity=Severity.P2,
        patterns=[
            build_pattern(r"\[antd: Cascader\] changeOnSelect only works with showSearch"),
        ],
        message_template="Cascader changeOnSelect requires showSearch",
        suggestion="Add showSearch={{ filter: ... }} when using changeOnSelect",
        framework="antd",
    ),

    # P0: Table key duplication
    DetectionRule(
        id="antd-table-duplicate-key",
        name="Ant Design Table duplicate key warning",
        severity=Severity.P0,
        patterns=[
            build_pattern(r"Encountered two children with the same key"),
        ],
        message_template="Duplicate key in Table data",
        suggestion="Use composite keys when merging data sources, e.g., id: `${type}-${row.id}`",
        framework="antd",
    ),
]
