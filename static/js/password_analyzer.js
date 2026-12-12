
"use strict";

document.addEventListener("DOMContentLoaded", () => {
    const $ = (id) => document.getElementById(id);

    const input = $("passwordInput");
    const strengthBar = $("strengthBar");
    const strengthLabel = $("strengthLabel");
    const strengthScore = $("strengthScore");
    const passwordLength = $("passwordLength");
    const characterTypes = $("characterTypes");
    const crackTime = $("crackTime");
    const suggestions = $("passwordSuggestions");

    const commonPasswords = new Set([
        "password",
        "password123",
        "123456",
        "12345678",
        "123456789",
        "1234567890",
        "qwerty",
        "qwerty123",
        "admin",
        "admin123",
        "welcome",
        "welcome123",
        "letmein",
        "iloveyou",
        "abc123",
        "111111",
        "000000",
        "passw0rd",
        "test123",
        "secret",
        "dragon",
        "monkey"
    ]);

    function detectPatterns(password) {
        const lower = password.toLowerCase();

        const common = commonPasswords.has(lower);

        const repeated = /(.)\1{2,}/u.test(password);

        const sequences = [
            "abcdefghijklmnopqrstuvwxyz",
            "zyxwvutsrqponmlkjihgfedcba",
            "0123456789",
            "9876543210",
            "qwertyuiop",
            "asdfghjkl",
            "zxcvbnm"
        ];

        const sequenceFound = sequences.some((sequence) => {
            for (let i = 0; i <= sequence.length - 4; i++) {
                if (lower.includes(sequence.slice(i, i + 4))) {
                    return true;
                }
            }
            return false;
        });

        const predictable =
            /(?:password|admin|welcome|qwerty|letmein|1234)/i
                .test(password);

        return {
            common,
            repeated,
            sequenceFound,
            predictable,
            weak: common || repeated ||
                  sequenceFound || predictable
        };
    }

    function updateRule(id, passed, label) {
        const element = $(id);
        element.textContent =
            (passed ? "✓ " : "○ ") + label;

        element.classList.toggle("passed", passed);
        element.classList.toggle("failed", !passed);
    }

    function formatTime(seconds) {
        if (seconds < 1) return "Under 1 second";
        if (seconds < 60) return "Under 1 minute";
        if (seconds < 3600) return "Minutes";
        if (seconds < 86400) return "Hours";
        if (seconds < 2592000) return "Days";
        if (seconds < 31536000) return "Months";
        if (seconds < 315360000) return "Years";
        if (seconds < 315360000000) return "Centuries";
        return "Extremely long";
    }

    function analyzePassword(password) {
        if (!password) {
            strengthBar.style.width = "0%";
            strengthBar.style.background = "#64748b";
            strengthLabel.textContent = "Waiting for input";
            strengthScore.textContent = "0 / 100";
            passwordLength.textContent = "0";
            characterTypes.textContent = "0 / 4";
            crackTime.textContent = "—";

            [
                ["ruleLength", "At least 12 characters"],
                ["ruleUpper", "Uppercase letters"],
                ["ruleLower", "Lowercase letters"],
                ["ruleNumber", "Numbers"],
                ["ruleSymbol", "Special characters"],
                ["rulePattern", "No obvious patterns"]
            ].forEach(([id, label]) => {
                updateRule(id, false, label);
            });

            suggestions.textContent =
                "Enter a sample password to receive feedback.";
            return;
        }

        const length = Array.from(password).length;
        const upper = /[A-Z]/.test(password);
        const lower = /[a-z]/.test(password);
        const number = /[0-9]/.test(password);
        const symbol = /[^A-Za-z0-9]/u.test(password);

        const types = [upper, lower, number, symbol]
            .filter(Boolean).length;

        const patterns = detectPatterns(password);

        let score = 0;

        // Length is weighted more heavily than
        // arbitrary character-composition rules.
        score += Math.min(length * 3, 60);
        score += types * 8;

        if (length >= 16) score += 8;
        if (length >= 20) score += 8;

        if (patterns.repeated) score -= 25;
        if (patterns.sequenceFound) score -= 30;
        if (patterns.predictable) score -= 35;
        if (patterns.common) score = 0;

        if (length < 8) score = Math.min(score, 20);
        else if (length < 12) score = Math.min(score, 45);

        if (patterns.weak) score = Math.min(score, 45);

        score = Math.max(0, Math.min(100, score));

        let label = "Very Weak";
        let color = "#ef4444";

        if (score >= 80) {
            label = "Strong";
            color = "#22c55e";
        } else if (score >= 60) {
            label = "Good";
            color = "#38bdf8";
        } else if (score >= 40) {
            label = "Moderate";
            color = "#f59e0b";
        } else if (score >= 20) {
            label = "Weak";
            color = "#fb923c";
        }

        strengthBar.style.width = `${score}%`;
        strengthBar.style.background = color;
        strengthLabel.textContent = label;
        strengthLabel.style.color = color;
        strengthScore.textContent = `${score} / 100`;
        passwordLength.textContent = length;
        characterTypes.textContent = `${types} / 4`;

        updateRule(
            "ruleLength", length >= 12,
            "At least 12 characters"
        );
        updateRule(
            "ruleUpper", upper, "Uppercase letters"
        );
        updateRule(
            "ruleLower", lower, "Lowercase letters"
        );
        updateRule(
            "ruleNumber", number, "Numbers"
        );
        updateRule(
            "ruleSymbol", symbol, "Special characters"
        );
        updateRule(
            "rulePattern", !patterns.weak,
            "No obvious patterns"
        );

        // Simplified uniform-random brute-force model.
        // Not a realistic estimate for human-chosen
        // or previously compromised passwords.
        let pool = 0;
        if (upper) pool += 26;
        if (lower) pool += 26;
        if (number) pool += 10;
        if (symbol) pool += 32;

        const guessesPerSecond = 1e10;
        const log10Guesses =
            length * Math.log10(Math.max(pool, 1));

        let estimate = Math.pow(
            10,
            Math.min(308, log10Guesses)
        ) / (2 * guessesPerSecond);

        if (patterns.common) {
            crackTime.textContent =
                "Immediately guessable";
        } else if (patterns.weak) {
            crackTime.textContent =
                "Unreliable: predictable pattern";
        } else {
            crackTime.textContent = formatTime(estimate);
        }

        const advice = [];

        if (length < 12) {
            advice.push(
                "Use at least 12 characters; 16 or more is better."
            );
        }

        if (length < 16) {
            advice.push(
                "Consider a longer, unique passphrase."
            );
        }

        if (types < 3) {
            advice.push(
                "Consider additional character variety."
            );
        }

        if (patterns.common) {
            advice.push(
                "This is a commonly used password. Replace it."
            );
        }

        if (patterns.repeated) {
            advice.push(
                "Avoid repeated characters such as aaa or 111."
            );
        }

        if (patterns.sequenceFound) {
            advice.push(
                "Avoid keyboard and alphabetical sequences."
            );
        }

        if (patterns.predictable) {
            advice.push(
                "Avoid predictable words and number patterns."
            );
        }

        if (advice.length === 0) {
            advice.push(
                "Good sample. Use a unique password for each account."
            );
            advice.push(
                "Enable multifactor authentication where available."
            );
        }

        suggestions.replaceChildren();

        const list = document.createElement("ul");

        advice.forEach((message) => {
            const item = document.createElement("li");
            item.textContent = message;
            list.appendChild(item);
        });

        suggestions.appendChild(list);
    }

    // Cryptographically secure unbiased index selection.
    function secureIndex(max) {
        const range = 0x100000000;
        const limit = range - (range % max);
        const values = new Uint32Array(1);

        let value;

        do {
            crypto.getRandomValues(values);
            value = values[0];
        } while (value >= limit);

        return value % max;
    }

    function randomCharacter(characters) {
        return characters[secureIndex(characters.length)];
    }

    function shuffle(array) {
        for (let i = array.length - 1; i > 0; i--) {
            const j = secureIndex(i + 1);

            [array[i], array[j]] = [array[j], array[i]];
        }

        return array;
    }

    function generatePassword() {
        const groups = [];

        if ($("genUpper").checked) {
            groups.push("ABCDEFGHIJKLMNOPQRSTUVWXYZ");
        }

        if ($("genLower").checked) {
            groups.push("abcdefghijklmnopqrstuvwxyz");
        }

        if ($("genNumber").checked) {
            groups.push("0123456789");
        }

        if ($("genSymbol").checked) {
            groups.push("!@#$%^&*_-+=?");
        }

        const status = $("generatorStatus");

        if (!groups.length) {
            status.textContent =
                "Select at least one character category.";
            return;
        }

        const length = Number($("generatedLength").value);
        const allCharacters = groups.join("");

        const result = groups.map(randomCharacter);

        while (result.length < length) {
            result.push(randomCharacter(allCharacters));
        }

        const password = shuffle(result).join("");

        $("generatedPassword").textContent = password;
        input.value = password;

        analyzePassword(password);

        status.textContent =
            "Generated locally. No password was sent to the server.";
    }

    input.addEventListener("input", () => {
        analyzePassword(input.value);
    });

    $("togglePassword").addEventListener("click", () => {
        const showing = input.type === "text";

        input.type = showing ? "password" : "text";
        $("togglePassword").textContent =
            showing ? "Show" : "Hide";
    });

    $("clearPassword").addEventListener("click", () => {
        input.value = "";
        input.type = "password";
        $("togglePassword").textContent = "Show";
        analyzePassword("");
    });

    $("generatedLength").addEventListener("input", () => {
        $("generatedLengthLabel").textContent =
            $("generatedLength").value;
    });

    $("generatePassword").addEventListener(
        "click",
        generatePassword
    );

    $("copyGenerated").addEventListener(
        "click",
        async () => {
            const value =
                $("generatedPassword").textContent.trim();

            if (
                value ===
                "Your generated password appears here."
            ) {
                $("generatorStatus").textContent =
                    "Generate a password first.";
                return;
            }

            try {
                await navigator.clipboard.writeText(value);

                $("generatorStatus").textContent =
                    "Password copied to clipboard.";
            } catch {
                $("generatorStatus").textContent =
                    "Clipboard unavailable. Copy manually.";
            }
        }
    );

    analyzePassword("");
});
