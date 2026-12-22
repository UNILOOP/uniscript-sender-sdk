<?php

// Repository-only bootstrap for running the driver without installing Composer.
spl_autoload_register(static function (string $class): void {
    $prefix = 'Uniscript\\Sender\\';
    if (str_starts_with($class, $prefix)) {
        $path = __DIR__ . '/src/' . substr($class, strlen($prefix)) . '.php';
        if (is_file($path)) {
            require $path;
        }
    }
});
