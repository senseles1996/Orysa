/*! OpenCut Classic · cf5e79e919144200294fb9fed22a222592a0aeea
https://github.com/OpenCut-app/opencut-classic
Adapted from apps/web/src/{animation/{bezier,interpolation},subtitles/{srt,ass}}.ts
TypeScript removed. Time is expressed in integer milliseconds in this adapter.
Copyright 2025-2026 OpenCut

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the “Software”), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

*/
const mediaTime=({ticks})=>Math.round(ticks);
const clamp=({value,min,max})=>Math.min(max,Math.max(min,value));
const BEZIER_SOLVE_ITERATIONS = 20;
export function getBezierPoint({ progress, p0, p1, p2, p3 }) {
    const mt = 1 - progress;
    return mt * mt * mt * p0 + 3 * mt * mt * progress * p1 + 3 * mt * progress * progress * p2 + progress * progress * progress * p3;
}
export function getDefaultRightHandle({ leftKey, rightKey }) {
    const span = rightKey.time - leftKey.time;
    const valueDelta = rightKey.value - leftKey.value;
    return {
        dt: span / 3,
        dv: valueDelta / 3
    };
}
export function getDefaultLeftHandle({ leftKey, rightKey }) {
    const span = rightKey.time - leftKey.time;
    const valueDelta = rightKey.value - leftKey.value;
    return {
        dt: -span / 3,
        dv: -valueDelta / 3
    };
}
export function solveBezierProgressForTime({ time, leftKey, rightKey }) {
    let lower = 0;
    let upper = 1;
    const rightHandle = leftKey.rightHandle ?? getDefaultRightHandle({
        leftKey,
        rightKey
    });
    const leftHandle = rightKey.leftHandle ?? getDefaultLeftHandle({
        leftKey,
        rightKey
    });
    for(let iteration = 0; iteration < BEZIER_SOLVE_ITERATIONS; iteration++){
        const mid = (lower + upper) / 2;
        const estimate = getBezierPoint({
            progress: mid,
            p0: leftKey.time,
            p1: leftKey.time + rightHandle.dt,
            p2: rightKey.time + leftHandle.dt,
            p3: rightKey.time
        });
        if (estimate < time) {
            lower = mid;
        } else {
            upper = mid;
        }
    }
    return (lower + upper) / 2;
}

function byTimeAscending({ leftTime, rightTime }) {
    return leftTime - rightTime;
}
function isWithinTimePair({ time, leftTime, rightTime }) {
    return time >= leftTime && time <= rightTime;
}
function lerpNumber({ leftValue, rightValue, progress }) {
    return leftValue + (rightValue - leftValue) * progress;
}
function normalizeRightHandle({ handle, leftKey, rightKey }) {
    if (!handle) {
        return undefined;
    }
    const span = mediaTime({
        ticks: Math.max(1, rightKey.time - leftKey.time)
    });
    return {
        dt: mediaTime({
            ticks: Math.min(span, Math.max(0, handle.dt))
        }),
        dv: handle.dv
    };
}
function normalizeLeftHandle({ handle, leftKey, rightKey }) {
    if (!handle) {
        return undefined;
    }
    const span = mediaTime({
        ticks: Math.max(1, rightKey.time - leftKey.time)
    });
    return {
        dt: mediaTime({
            ticks: Math.max(-span, Math.min(0, handle.dt))
        }),
        dv: handle.dv
    };
}
function normalizeScalarKey({ key }) {
    return {
        ...key,
        tangentMode: key.tangentMode ?? "flat",
        segmentToNext: key.segmentToNext ?? "linear"
    };
}
export function normalizeScalarChannel({ channel }) {
    const sortedKeys = [
        ...channel.keys
    ].map((key)=>normalizeScalarKey({
            key
        })).sort((leftKey, rightKey)=>byTimeAscending({
            leftTime: leftKey.time,
            rightTime: rightKey.time
        }));
    const nextKeys = sortedKeys.map((key, index)=>{
        const previousKey = sortedKeys[index - 1];
        const nextKey = sortedKeys[index + 1];
        return {
            ...key,
            leftHandle: previousKey != null ? normalizeLeftHandle({
                handle: key.leftHandle,
                leftKey: previousKey,
                rightKey: key
            }) : undefined,
            rightHandle: nextKey != null ? normalizeRightHandle({
                handle: key.rightHandle,
                leftKey: key,
                rightKey: nextKey
            }) : undefined
        };
    });
    return {
        ...channel,
        keys: nextKeys
    };
}
export function normalizeDiscreteChannel({ channel }) {
    return {
        ...channel,
        keys: [
            ...channel.keys
        ].sort((leftKeyframe, rightKeyframe)=>byTimeAscending({
                leftTime: leftKeyframe.time,
                rightTime: rightKeyframe.time
            }))
    };
}
export function isScalarChannel(channel) {
    return "extrapolation" in channel || channel.keys.some((keyframe)=>"segmentToNext" in keyframe);
}
export function normalizeChannel({ channel }) {
    return isScalarChannel(channel) ? normalizeScalarChannel({
        channel
    }) : normalizeDiscreteChannel({
        channel
    });
}
function extrapolateScalarEdge({ mode, edgeKey, neighborKey, time }) {
    if (mode === "hold" || !neighborKey) {
        return edgeKey.value;
    }
    const span = neighborKey.time - edgeKey.time;
    if (span === 0) {
        return edgeKey.value;
    }
    return edgeKey.value + (time - edgeKey.time) / span * (neighborKey.value - edgeKey.value);
}
export function getScalarSegmentInterpolation({ segment }) {
    if (segment === "step") {
        return "hold";
    }
    return segment === "bezier" ? "bezier" : "linear";
}
export function getScalarChannelValueAtTime({ channel, time, fallbackValue }) {
    if (!channel || channel.keys.length === 0) {
        return fallbackValue;
    }
    const normalizedChannel = normalizeScalarChannel({
        channel
    });
    const firstKey = normalizedChannel.keys[0];
    const lastKey = normalizedChannel.keys[normalizedChannel.keys.length - 1];
    if (!firstKey || !lastKey) {
        return fallbackValue;
    }
    if (time <= firstKey.time) {
        if (time < firstKey.time) {
            return extrapolateScalarEdge({
                mode: normalizedChannel.extrapolation?.before ?? "hold",
                edgeKey: firstKey,
                neighborKey: normalizedChannel.keys[1],
                time
            });
        }
        return firstKey.value;
    }
    if (time >= lastKey.time) {
        if (time > lastKey.time) {
            return extrapolateScalarEdge({
                mode: normalizedChannel.extrapolation?.after ?? "hold",
                edgeKey: lastKey,
                neighborKey: normalizedChannel.keys[normalizedChannel.keys.length - 2],
                time
            });
        }
        return lastKey.value;
    }
    for(let keyIndex = 0; keyIndex < normalizedChannel.keys.length - 1; keyIndex++){
        const leftKey = normalizedChannel.keys[keyIndex];
        const rightKey = normalizedChannel.keys[keyIndex + 1];
        if (time === rightKey.time) {
            return rightKey.value;
        }
        if (!isWithinTimePair({
            time,
            leftTime: leftKey.time,
            rightTime: rightKey.time
        })) {
            continue;
        }
        if (leftKey.segmentToNext === "step") {
            return leftKey.value;
        }
        const span = rightKey.time - leftKey.time;
        if (span === 0) {
            return rightKey.value;
        }
        const progress = clamp({
            value: (time - leftKey.time) / span,
            min: 0,
            max: 1
        });
        if (leftKey.segmentToNext === "linear") {
            return lerpNumber({
                leftValue: leftKey.value,
                rightValue: rightKey.value,
                progress
            });
        }
        const curveProgress = solveBezierProgressForTime({
            time,
            leftKey,
            rightKey
        });
        const rightHandle = leftKey.rightHandle ?? getDefaultRightHandle({
            leftKey,
            rightKey
        });
        const leftHandle = rightKey.leftHandle ?? getDefaultLeftHandle({
            leftKey,
            rightKey
        });
        return getBezierPoint({
            progress: curveProgress,
            p0: leftKey.value,
            p1: leftKey.value + rightHandle.dv,
            p2: rightKey.value + leftHandle.dv,
            p3: rightKey.value
        });
    }
    return lastKey.value;
}
export function getDiscreteChannelValueAtTime({ channel, time, fallbackValue }) {
    if (!channel || channel.keys.length === 0) {
        return fallbackValue;
    }
    const normalizedChannel = normalizeDiscreteChannel({
        channel
    });
    let currentValue = fallbackValue;
    for (const key of normalizedChannel.keys){
        if (time < key.time) {
            break;
        }
        currentValue = key.value;
    }
    return currentValue;
}
export function getChannelValueAtTime({ channel, time, fallbackValue }) {
    if (!channel || channel.keys.length === 0) {
        return fallbackValue;
    }
    if (typeof fallbackValue === "number") {
        return isScalarChannel(channel) ? getScalarChannelValueAtTime({
            channel,
            time,
            fallbackValue
        }) : fallbackValue;
    }
    if (typeof fallbackValue !== "string" && typeof fallbackValue !== "boolean") {
        return fallbackValue;
    }
    return getDiscreteChannelValueAtTime({
        channel: isScalarChannel(channel) ? undefined : channel,
        time,
        fallbackValue
    });
}

const TIMESTAMP_SEPARATOR = /\s*-->\s*/;
const TIMESTAMP_PATTERN = /^(\d{2}:\d{2}:\d{2}[,.]\d{1,3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{1,3})/;
export function parseSrt({ input }) {
    const normalized = input.replace(/\r\n?/g, "\n").trim();
    if (!normalized) {
        return {
            captions: [],
            skippedCueCount: 0,
            warnings: []
        };
    }
    const blocks = normalized.split(/\n{2,}/);
    const cues = [];
    let skippedCueCount = 0;
    for (const block of blocks){
        const lines = block.split("\n").map((line)=>line.trim()).filter((line)=>line.length > 0);
        if (lines.length < 2) {
            skippedCueCount += 1;
            continue;
        }
        const timestampIndex = TIMESTAMP_SEPARATOR.test(lines[0]) ? 0 : 1;
        const timestampLine = lines[timestampIndex];
        if (!timestampLine || !TIMESTAMP_PATTERN.test(timestampLine)) {
            skippedCueCount += 1;
            continue;
        }
        const textLines = lines.slice(timestampIndex + 1);
        const text = textLines.join("\n").trim();
        if (!text) {
            skippedCueCount += 1;
            continue;
        }
        const [rawStart, rawEnd] = timestampLine.split(TIMESTAMP_SEPARATOR);
        if (!rawStart || !rawEnd) {
            skippedCueCount += 1;
            continue;
        }
        const startTime = parseSrtTimestamp({
            input: rawStart
        });
        const endTime = parseSrtTimestamp({
            input: rawEnd
        });
        const duration = endTime - startTime;
        if (!Number.isFinite(startTime) || !Number.isFinite(endTime) || duration <= 0) {
            skippedCueCount += 1;
            continue;
        }
        cues.push({
            text,
            startTime,
            duration
        });
    }
    return {
        captions: cues,
        skippedCueCount,
        warnings: []
    };
}
function parseSrtTimestamp({ input }) {
    const normalized = input.trim().replace(",", ".");
    const match = normalized.match(/^(\d{2}):(\d{2}):(\d{2})\.(\d{1,3})$/);
    if (!match) {
        return Number.NaN;
    }
    const [, hours, minutes, seconds, milliseconds] = match;
    const parsedHours = Number.parseInt(hours, 10);
    const parsedMinutes = Number.parseInt(minutes, 10);
    const parsedSeconds = Number.parseInt(seconds, 10);
    const parsedMilliseconds = Number.parseInt(milliseconds.padEnd(3, "0"), 10);
    return parsedHours * 3600 + parsedMinutes * 60 + parsedSeconds + parsedMilliseconds / 1000;
}

const ASS_DEFAULT_PLAY_RES_X = 384;
const ASS_DEFAULT_PLAY_RES_Y = 288;
const STYLE_SECTION_NAMES = new Set([
    "v4 styles",
    "v4+ styles"
]);
const ALIGNMENT_MAP = {
    1: {
        textAlign: "left",
        verticalAlign: "bottom"
    },
    2: {
        textAlign: "center",
        verticalAlign: "bottom"
    },
    3: {
        textAlign: "right",
        verticalAlign: "bottom"
    },
    4: {
        textAlign: "left",
        verticalAlign: "middle"
    },
    5: {
        textAlign: "center",
        verticalAlign: "middle"
    },
    6: {
        textAlign: "right",
        verticalAlign: "middle"
    },
    7: {
        textAlign: "left",
        verticalAlign: "top"
    },
    8: {
        textAlign: "center",
        verticalAlign: "top"
    },
    9: {
        textAlign: "right",
        verticalAlign: "top"
    }
};
export function parseAss({ input }) {
    const normalized = input.replace(/\r\n?/g, "\n").trim();
    if (!normalized) {
        return {
            captions: [],
            skippedCueCount: 0,
            warnings: []
        };
    }
    const scriptInfo = {
        playResX: ASS_DEFAULT_PLAY_RES_X,
        playResY: ASS_DEFAULT_PLAY_RES_Y
    };
    const warnings = new Set();
    const styles = new Map();
    const captions = [];
    let currentSection = "";
    let styleFormat = null;
    let eventFormat = null;
    let skippedCueCount = 0;
    let strippedInlineTagCueCount = 0;
    let skippedNonDialogueEventCount = 0;
    let ignoredEffectCount = 0;
    let missingStyleCueCount = 0;
    let usesHeavilyUnsupportedStyles = false;
    for (const rawLine of normalized.split("\n")){
        const line = rawLine.trim();
        if (!line || line.startsWith(";")) {
            continue;
        }
        const sectionMatch = line.match(/^\[(.+)\]$/);
        if (sectionMatch) {
            currentSection = sectionMatch[1].trim().toLowerCase();
            continue;
        }
        if (currentSection === "script info") {
            const [rawKey, ...rest] = line.split(":");
            if (!rawKey || rest.length === 0) continue;
            const key = rawKey.trim().toLowerCase();
            const value = rest.join(":").trim();
            const parsedValue = parseFloat(value);
            if (!Number.isFinite(parsedValue) || parsedValue <= 0) {
                continue;
            }
            if (key === "playresx") {
                scriptInfo.playResX = parsedValue;
            }
            if (key === "playresy") {
                scriptInfo.playResY = parsedValue;
            }
            continue;
        }
        if (STYLE_SECTION_NAMES.has(currentSection)) {
            if (line.startsWith("Format:")) {
                styleFormat = parseAssFormat({
                    line
                });
                continue;
            }
            if (line.startsWith("Style:") && styleFormat) {
                const values = splitAssFields({
                    value: line.slice("Style:".length).trim(),
                    expectedFieldCount: styleFormat.length
                });
                if (values.length !== styleFormat.length) {
                    continue;
                }
                const record = mapFieldsToRecord({
                    fields: styleFormat,
                    values
                });
                if (!record.name) {
                    continue;
                }
                const mappedStyle = mapAssStyleToSubtitleStyle({
                    style: record,
                    scriptInfo
                });
                usesHeavilyUnsupportedStyles ||= mappedStyle.hasUnsupportedFeatures;
                styles.set(record.name.toLowerCase(), mappedStyle.style);
            }
            continue;
        }
        if (currentSection !== "events") {
            continue;
        }
        if (line.startsWith("Format:")) {
            eventFormat = parseAssFormat({
                line
            });
            continue;
        }
        if (!eventFormat) {
            continue;
        }
        if (line.startsWith("Dialogue:")) {
            const values = splitAssFields({
                value: line.slice("Dialogue:".length).trim(),
                expectedFieldCount: eventFormat.length
            });
            if (values.length !== eventFormat.length) {
                skippedCueCount += 1;
                continue;
            }
            const record = mapFieldsToRecord({
                fields: eventFormat,
                values
            });
            const startTime = parseAssTimestamp({
                input: record.start
            });
            const endTime = parseAssTimestamp({
                input: record.end
            });
            const duration = endTime - startTime;
            if (!Number.isFinite(startTime) || !Number.isFinite(endTime) || duration <= 0) {
                skippedCueCount += 1;
                continue;
            }
            const strippedText = stripAssText({
                input: record.text ?? ""
            });
            strippedInlineTagCueCount += strippedText.hadInlineTags ? 1 : 0;
            if (!strippedText.text) {
                skippedCueCount += 1;
                continue;
            }
            if (record.effect?.trim()) {
                ignoredEffectCount += 1;
            }
            const referencedStyleName = record.style?.trim().toLowerCase();
            const referencedStyle = referencedStyleName ? styles.get(referencedStyleName) : undefined;
            if (referencedStyleName && !referencedStyle) {
                missingStyleCueCount += 1;
            }
            const style = referencedStyle ?? styles.get("default");
            captions.push({
                text: strippedText.text,
                startTime,
                duration,
                style
            });
            continue;
        }
        if (line.includes(":")) {
            skippedNonDialogueEventCount += 1;
        }
    }
    if (strippedInlineTagCueCount > 0) {
        warnings.add(`Stripped unsupported ASS inline override tags from ${strippedInlineTagCueCount} subtitle cue(s).`);
    }
    if (ignoredEffectCount > 0) {
        warnings.add(`Ignored ASS event effects in ${ignoredEffectCount} subtitle cue(s).`);
    }
    if (missingStyleCueCount > 0) {
        warnings.add(`Fell back to default subtitle styling for ${missingStyleCueCount} cue(s) that referenced missing ASS styles.`);
    }
    if (skippedNonDialogueEventCount > 0) {
        warnings.add(`Ignored ${skippedNonDialogueEventCount} non-dialogue ASS event(s).`);
    }
    if (usesHeavilyUnsupportedStyles) {
        warnings.add("Ignored unsupported ASS style features such as outline, shadow, rotation, or scaling.");
    }
    return {
        captions,
        skippedCueCount,
        warnings: [
            ...warnings
        ]
    };
}
function parseAssFormat({ line }) {
    return line.slice(line.indexOf(":") + 1).split(",").map((field)=>field.trim().toLowerCase());
}
function splitAssFields({ value, expectedFieldCount }) {
    if (expectedFieldCount <= 1) {
        return [
            value
        ];
    }
    const result = [];
    let current = "";
    for (const character of value){
        if (character === "," && result.length < expectedFieldCount - 1) {
            result.push(current.trim());
            current = "";
            continue;
        }
        current += character;
    }
    result.push(current.trim());
    return result;
}
function mapFieldsToRecord({ fields, values }) {
    const record = {};
    for(let index = 0; index < fields.length; index++){
        record[fields[index]] = values[index];
    }
    return record;
}
function parseAssTimestamp({ input }) {
    if (!input) {
        return Number.NaN;
    }
    const match = input.trim().match(/^(\d+):(\d{2}):(\d{2})[.](\d{1,2}|\d{3})$/);
    if (!match) {
        return Number.NaN;
    }
    const [, hours, minutes, seconds, fraction] = match;
    const parsedHours = Number.parseInt(hours, 10);
    const parsedMinutes = Number.parseInt(minutes, 10);
    const parsedSeconds = Number.parseInt(seconds, 10);
    const parsedMilliseconds = Number.parseInt(fraction.padEnd(3, "0"), 10);
    return parsedHours * 3600 + parsedMinutes * 60 + parsedSeconds + parsedMilliseconds / 1000;
}
function stripAssText({ input }) {
    const hadInlineTags = /\{[^}]*\}/.test(input);
    const text = input.replace(/\{[^}]*\}/g, "").replace(/\\N/gi, "\n").replace(/\\h/g, " ").replace(/\\n/g, "\n").trim();
    return {
        text,
        hadInlineTags
    };
}
function mapAssStyleToSubtitleStyle({ style, scriptInfo }) {
    const fontSize = parseFloat(style.fontsize ?? "");
    const primaryColor = parseAssColor({
        input: style.primarycolour
    });
    const backColor = parseAssColor({
        input: style.backcolour
    });
    const bold = parseAssBoolean({
        input: style.bold
    });
    const italic = parseAssBoolean({
        input: style.italic
    });
    const underline = parseAssBoolean({
        input: style.underline
    });
    const strikeOut = parseAssBoolean({
        input: style.strikeout
    });
    const borderStyle = parseFloat(style.borderstyle ?? "");
    const spacing = parseFloat(style.spacing ?? "");
    const alignment = parseFloat(style.alignment ?? "");
    const marginLeft = parseFloat(style.marginl ?? "");
    const marginRight = parseFloat(style.marginr ?? "");
    const marginVertical = parseFloat(style.marginv ?? "");
    const fontSizeRatioOfPlayHeight = Number.isFinite(fontSize) ? Math.round(fontSize / scriptInfo.playResY * 1000) / 1000 : null;
    const mappedAlignment = ALIGNMENT_MAP[Math.round(alignment)] ?? ALIGNMENT_MAP[2];
    const placement = Number.isFinite(marginLeft) || Number.isFinite(marginRight) || Number.isFinite(marginVertical) || mappedAlignment.verticalAlign !== "bottom" ? {
        verticalAlign: mappedAlignment.verticalAlign,
        marginLeftRatio: Number.isFinite(marginLeft) ? marginLeft / scriptInfo.playResX : undefined,
        marginRightRatio: Number.isFinite(marginRight) ? marginRight / scriptInfo.playResX : undefined,
        marginVerticalRatio: Number.isFinite(marginVertical) ? marginVertical / scriptInfo.playResY : undefined
    } : undefined;
    const styleOverrides = {
        ...style.fontname ? {
            fontFamily: style.fontname.trim()
        } : {},
        ...fontSizeRatioOfPlayHeight !== null && fontSizeRatioOfPlayHeight > 0 ? {
            fontSizeRatioOfPlayHeight
        } : {},
        ...primaryColor?.cssColor ? {
            color: primaryColor.cssColor
        } : {},
        ...bold !== null ? {
            fontWeight: bold ? "bold" : "normal"
        } : {},
        ...italic !== null ? {
            fontStyle: italic ? "italic" : "normal"
        } : {},
        ...underline || strikeOut ? {
            textDecoration: underline ? "underline" : strikeOut ? "line-through" : "none"
        } : {},
        ...Number.isFinite(spacing) ? {
            letterSpacing: spacing
        } : {},
        textAlign: mappedAlignment.textAlign,
        ...placement ? {
            placement
        } : {},
        ...backColor?.cssColor && Math.round(borderStyle) === 3 ? {
            background: {
                enabled: backColor.alpha > 0,
                color: backColor.alpha > 0 ? backColor.cssColor : "transparent"
            }
        } : {}
    };
    const hasUnsupportedFeatures = Math.round(borderStyle) !== 1 && Math.round(borderStyle) !== 3 ? true : (parseFloat(style.outline ?? "") || 0) > 0 || (parseFloat(style.shadow ?? "") || 0) > 0 || (parseFloat(style.angle ?? "") || 0) !== 0 || Number.isFinite(parseFloat(style.scalex ?? "")) && parseFloat(style.scalex ?? "") !== 100 || Number.isFinite(parseFloat(style.scaley ?? "")) && parseFloat(style.scaley ?? "") !== 100 || Boolean(underline && strikeOut);
    return {
        style: styleOverrides,
        hasUnsupportedFeatures
    };
}
function parseAssBoolean({ input }) {
    if (input === undefined) {
        return null;
    }
    const trimmed = input.trim();
    if (!trimmed) {
        return null;
    }
    const parsed = Number.parseInt(trimmed, 10);
    if (!Number.isFinite(parsed)) {
        return null;
    }
    return parsed !== 0;
}
function parseAssColor({ input }) {
    if (!input) {
        return null;
    }
    const normalized = input.trim().replace(/^&?H/i, "").padStart(8, "0");
    if (!/^[0-9a-fA-F]{8}$/.test(normalized)) {
        return null;
    }
    const alphaHex = normalized.slice(0, 2);
    const blueHex = normalized.slice(2, 4);
    const greenHex = normalized.slice(4, 6);
    const redHex = normalized.slice(6, 8);
    const red = Number.parseInt(redHex, 16);
    const green = Number.parseInt(greenHex, 16);
    const blue = Number.parseInt(blueHex, 16);
    const alpha = 1 - Number.parseInt(alphaHex, 16) / 255;
    if (alpha >= 1) {
        return {
            cssColor: `#${redHex}${greenHex}${blueHex}`.toLowerCase(),
            alpha
        };
    }
    return {
        cssColor: `rgba(${red}, ${green}, ${blue}, ${Math.round(alpha * 1000) / 1000})`,
        alpha
    };
}


export function ease(progress) {
  return getScalarChannelValueAtTime({
    channel:{keys:[
      {time:0,value:0,segmentToNext:"bezier",rightHandle:{dt:400,dv:0}},
      {time:1000,value:1,leftHandle:{dt:-400,dv:0}}
    ]},time:Math.round(progress*1000),fallbackValue:0
  });
}

export function captions(input,ass){
  const cues=(ass?parseAss:parseSrt)({input}).captions;
  return cues.filter(c=>c.startTime>=0 && c.duration>0 && c.text.trim())
    .sort((a,b)=>a.startTime-b.startTime)
    .map(c=>({start:c.startTime,end:c.startTime+c.duration,text:c.text.slice(0,512)}));
}
